"""
PDF Extractor using Google Gemini Vision API
Extracts structured ESG activity data from PDF documents
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import google.generativeai as genai
from PIL import Image
import PyPDF2
import io

# from models.activity_model import ActivityRecord, ActivityType, SourceType, EmissionScope, ExtractionResult
import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.activity_model import ActivityRecord, ActivityType, SourceType, EmissionScope, ExtractionResult
from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TEMPERATURE,
    GEMINI_MAX_RETRIES,
    EXTRACTION_PROMPT_TEMPLATE,
    CONFIDENCE_THRESHOLD_AUTO_ACCEPT,
    CONFIDENCE_THRESHOLD_SUGGEST,
    STATE_ABBREVIATIONS,
)


logger = logging.getLogger(__name__)


class PDFExtractor:
    """
    Extracts ESG activity data from PDF documents using Gemini Vision API
    
    Features:
    - Multimodal extraction (text + layout understanding)
    - Table detection and extraction
    - Confidence scoring
    - Retry logic for robustness
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize PDF extractor with Gemini API"""
        self.api_key = api_key or GEMINI_API_KEY
        
        if not self.api_key:
            raise ValueError("Gemini API key not provided. Set GEMINI_API_KEY environment variable.")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(GEMINI_MODEL)
        
        logger.info(f"Initialized PDFExtractor with model: {GEMINI_MODEL}")
    
    def extract_from_pdf(
        self, 
        pdf_path: str, 
        document_type: str = "unknown"
    ) -> ExtractionResult:
        """
        Main extraction method for PDF documents
        
        Args:
            pdf_path: Path to PDF file
            document_type: Classified document type (electricity_bill, fuel_invoice, etc.)
        
        Returns:
            ExtractionResult with extracted activities
        """
        logger.info(f"Starting extraction from PDF: {pdf_path}")
        
        result = ExtractionResult(
            document_path=pdf_path,
            document_type=document_type,
            extraction_method="gemini_vision"
        )
        
        try:
            # Read PDF and convert to images for vision API
            pdf_images = self._pdf_to_images(pdf_path)
            
            if not pdf_images:
                result.success = False
                result.errors.append("Failed to convert PDF to images")
                return result
            
            # Extract text from each page using Gemini Vision
            all_activities = []
            
            for page_num, image in enumerate(pdf_images, start=1):
                logger.info(f"Processing page {page_num}/{len(pdf_images)}")
                
                page_activities = self._extract_from_image(
                    image, 
                    document_type, 
                    page_num
                )
                
                # Add source document page number
                for activity in page_activities:
                    activity.source_document = pdf_path
                    activity.source_document_page = page_num
                    activity.source = SourceType.BILL
                
                all_activities.extend(page_activities)
            
            result.activities = all_activities
            result.extraction_confidence = self._calculate_overall_confidence(all_activities)
            
            # Validation warnings
            for activity in all_activities:
                issues = activity.validate()
                if issues:
                    result.warnings.extend([f"Activity {activity.activity_id}: {issue}" for issue in issues])
                    activity.requires_user_confirmation = True
            
            logger.info(f"Extracted {len(all_activities)} activities from {len(pdf_images)} pages")
            
        except Exception as e:
            logger.error(f"Error during PDF extraction: {str(e)}", exc_info=True)
            result.success = False
            result.errors.append(f"Extraction error: {str(e)}")
        
        return result
    
    def _pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """
        Convert PDF pages to images for vision API
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            List of PIL Images (one per page)
        """
        images = []
        
        try:
            # Try using pdf2image (requires poppler)
            try:
                from pdf2image import convert_from_path
                images = convert_from_path(pdf_path, dpi=200)
                logger.debug(f"Converted PDF to {len(images)} images using pdf2image")
            except ImportError:
                logger.warning("pdf2image not available, falling back to PyMuPDF")
                
                # Fallback to PyMuPDF
                try:
                    import fitz  # PyMuPDF
                    
                    pdf_document = fitz.open(pdf_path)
                    for page_num in range(len(pdf_document)):
                        page = pdf_document[page_num]
                        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better quality
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        images.append(img)
                    
                    logger.debug(f"Converted PDF to {len(images)} images using PyMuPDF")
                except ImportError:
                    logger.error("Neither pdf2image nor PyMuPDF available for PDF processing")
        
        except Exception as e:
            logger.error(f"Error converting PDF to images: {str(e)}")
        
        return images
    
    def _extract_from_image(
        self, 
        image: Image.Image, 
        document_type: str,
        page_num: int
    ) -> List[ActivityRecord]:
        """
        Extract activities from a single page image using Gemini Vision
        
        Args:
            image: PIL Image of document page
            document_type: Type of document
            page_num: Page number
        
        Returns:
            List of ActivityRecord objects
        """
        activities = []
        
        try:
            # Prepare prompt
            prompt = EXTRACTION_PROMPT_TEMPLATE.format(document_type=document_type)
            
            # Call Gemini Vision API with retry logic
            for attempt in range(GEMINI_MAX_RETRIES):
                try:
                    logger.debug(f"Gemini API call attempt {attempt + 1}/{GEMINI_MAX_RETRIES}")
                    
                    response = self.model.generate_content(
                        [prompt, image],
                        generation_config=genai.types.GenerationConfig(
                            temperature=GEMINI_TEMPERATURE,
                        )
                    )
                    
                    # Parse JSON response
                    response_text = response.text.strip()
                    
                    # Clean up markdown code block if present
                    if response_text.startswith("```json"):
                        response_text = response_text[7:]
                    if response_text.startswith("```"):
                        response_text = response_text[3:]
                    if response_text.endswith("```"):
                        response_text = response_text[:-3]
                    
                    response_text = response_text.strip()
                    
                    # Parse JSON
                    extracted_data = json.loads(response_text)
                    
                    # Convert to ActivityRecord objects
                    if "activities" in extracted_data:
                        for activity_data in extracted_data["activities"]:
                            activity = self._create_activity_from_dict(activity_data, document_type)
                            activities.append(activity)
                    
                    logger.info(f"Successfully extracted {len(activities)} activities from page {page_num}")
                    break
                
                except json.JSONDecodeError as e:
                    logger.warning(f"JSON parse error (attempt {attempt + 1}): {str(e)}")
                    if attempt == GEMINI_MAX_RETRIES - 1:
                        logger.error(f"Failed to parse JSON after {GEMINI_MAX_RETRIES} attempts")
                        logger.debug(f"Raw response: {response_text}")
                
                except Exception as e:
                    logger.warning(f"Gemini API error (attempt {attempt + 1}): {str(e)}")
                    if attempt == GEMINI_MAX_RETRIES - 1:
                        logger.error(f"Failed after {GEMINI_MAX_RETRIES} attempts")
                        raise
        
        except Exception as e:
            logger.error(f"Error extracting from image: {str(e)}", exc_info=True)
        
        return activities
    
    def _create_activity_from_dict(
        self, 
        data: Dict[str, Any], 
        document_type: str
    ) -> ActivityRecord:
        """
        Create ActivityRecord from extracted dictionary data
        
        Args:
            data: Extracted data dictionary
            document_type: Document type for context
        
        Returns:
            ActivityRecord object
        """
        activity = ActivityRecord()
        
        # Activity type
        if data.get("activity_type"):
            try:
                activity.activity_type = ActivityType(data["activity_type"].lower())
            except ValueError:
                logger.warning(f"Unknown activity type: {data['activity_type']}")
                activity.validation_issues.append(f"Unknown activity type: {data['activity_type']}")
        
        # Quantity and unit
        activity.quantity = float(data.get("quantity", 0))
        activity.unit = data.get("unit", "")
        
        # Dates
        if data.get("date"):
            activity.date = self._parse_date(data["date"])
        if data.get("period_start"):
            activity.period_start = self._parse_date(data["period_start"])
        if data.get("period_end"):
            activity.period_end = self._parse_date(data["period_end"])
        
        # Geographic info
        activity.region_country = "India"
        if data.get("region_state"):
            activity.region_state = self._normalize_state(data["region_state"])
        activity.region_city = data.get("region_city")
        
        # Supplier info
        activity.supplier_name = data.get("supplier_name")
        
        # Metadata
        activity.notes = data.get("notes", "")
        activity.confidence_score = float(data.get("confidence_score", 0.5))
        activity.extraction_method = "gemini_vision"
        
        # Infer scope
        activity.infer_scope()
        
        # Determine if user confirmation needed
        if activity.confidence_score < CONFIDENCE_THRESHOLD_AUTO_ACCEPT:
            activity.requires_user_confirmation = True
        
        return activity
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime object"""
        if not date_str:
            return None
        
        # Try different date formats
        date_formats = [
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d/%m/%Y",
            "%Y/%m/%d",
            "%d %B %Y",
            "%d %b %Y",
            "%B %d, %Y",
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        logger.warning(f"Could not parse date: {date_str}")
        return None
    
    def _normalize_state(self, state_str: str) -> str:
        """Normalize state name (handle abbreviations)"""
        if not state_str:
            return ""
        
        # Check if it's an abbreviation
        state_upper = state_str.strip().upper()
        if state_upper in STATE_ABBREVIATIONS:
            return STATE_ABBREVIATIONS[state_upper]
        
        # Return as-is (might be full name)
        return state_str.strip()
    
    def _calculate_overall_confidence(self, activities: List[ActivityRecord]) -> float:
        """Calculate overall extraction confidence"""
        if not activities:
            return 0.0
        
        total_confidence = sum(act.confidence_score for act in activities)
        return total_confidence / len(activities)


def main():
    """Test the PDF extractor"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python pdf_extractor.py <path_to_pdf>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    extractor = PDFExtractor()
    result = extractor.extract_from_pdf(pdf_path, "electricity_bill")
    
    print("\n" + "="*80)
    print("EXTRACTION RESULTS")
    print("="*80)
    print(f"\nDocument: {result.document_path}")
    print(f"Type: {result.document_type}")
    print(f"Success: {result.success}")
    print(f"Confidence: {result.extraction_confidence:.2%}")
    print(f"\nActivities extracted: {len(result.activities)}")
    
    for i, activity in enumerate(result.activities, 1):
        print(f"\n--- Activity {i} ---")
        print(f"Type: {activity.activity_type}")
        print(f"Quantity: {activity.quantity} {activity.unit}")
        print(f"Date: {activity.date}")
        print(f"State: {activity.region_state}")
        print(f"Confidence: {activity.confidence_score:.2%}")
        print(f"Needs confirmation: {activity.requires_user_confirmation}")
    
    if result.errors:
        print(f"\nErrors: {result.errors}")
    if result.warnings:
        print(f"\nWarnings: {result.warnings}")


if __name__ == "__main__":
    main()
