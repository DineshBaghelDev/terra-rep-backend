"""
Document Classifier - Automatically classifies uploaded documents
by type (electricity bill, fuel invoice, etc.)
"""

import logging
from pathlib import Path
from typing import Dict, Tuple
import PyPDF2
from collections import Counter
import re

import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import DOCUMENT_TYPES


logger = logging.getLogger(__name__)


class DocumentClassifier:
    """
    Classifies documents into types based on content analysis
    
    Classification strategies:
    1. Keyword matching (primary)
    2. Pattern recognition (secondary)
    3. Confidence scoring
    """
    
    def __init__(self):
        """Initialize document classifier"""
        self.document_types = DOCUMENT_TYPES
        logger.info("Initialized DocumentClassifier")
    
    def classify_pdf(self, pdf_path: str) -> Tuple[str, float]:
        """
        Classify a PDF document
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Tuple of (document_type, confidence_score)
        """
        logger.info(f"Classifying PDF: {pdf_path}")
        
        try:
            # Extract text from PDF
            text = self._extract_text_from_pdf(pdf_path)
            
            if not text or len(text) < 50:
                logger.warning("Insufficient text for classification")
                return "unknown", 0.0
            
            # Classify based on text
            document_type, confidence = self._classify_text(text)
            
            logger.info(f"Classification: {document_type} (confidence: {confidence:.2%})")
            return document_type, confidence
        
        except Exception as e:
            logger.error(f"Error classifying PDF: {str(e)}", exc_info=True)
            return "unknown", 0.0
    
    def classify_csv(self, csv_path: str) -> Tuple[str, float]:
        """
        Classify a CSV document (usually generic activities)
        
        Args:
            csv_path: Path to CSV file
        
        Returns:
            Tuple of (document_type, confidence_score)
        """
        logger.info(f"Classifying CSV: {csv_path}")
        
        try:
            # Read first few lines
            with open(csv_path, 'r', encoding='utf-8') as f:
                header = f.readline()
                sample_lines = [f.readline() for _ in range(5)]
            
            # Combine for analysis
            text = header + " ".join(sample_lines)
            
            # Classify
            document_type, confidence = self._classify_text(text)
            
            logger.info(f"Classification: {document_type} (confidence: {confidence:.2%})")
            return document_type, confidence
        
        except Exception as e:
            logger.error(f"Error classifying CSV: {str(e)}", exc_info=True)
            return "unknown", 0.5  # CSV gets default confidence
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text content from PDF
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Extracted text
        """
        text = ""
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Extract text from first 3 pages (usually sufficient)
                num_pages = min(len(pdf_reader.pages), 3)
                
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + " "
            
            logger.debug(f"Extracted {len(text)} characters from PDF")
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
        
        return text.lower()
    
    def _classify_text(self, text: str) -> Tuple[str, float]:
        """
        Classify document based on text content
        
        Args:
            text: Document text (lowercase)
        
        Returns:
            Tuple of (document_type, confidence_score)
        """
        text_lower = text.lower()
        
        # Score each document type
        scores = {}
        
        for doc_type, config in self.document_types.items():
            keywords = config.get("keywords", [])
            score = self._calculate_keyword_score(text_lower, keywords)
            scores[doc_type] = score
        
        # Get best match
        if scores:
            best_type = max(scores, key=scores.get)
            best_score = scores[best_type]
            
            # Normalize confidence (keyword matches / total keywords)
            keywords_count = len(self.document_types[best_type]["keywords"])
            confidence = min(best_score / keywords_count, 1.0)
            
            # Require at least 2 keyword matches
            if best_score >= 2:
                return best_type, confidence
        
        return "unknown", 0.0
    
    def _calculate_keyword_score(self, text: str, keywords: list) -> float:
        """
        Calculate keyword matching score
        
        Args:
            text: Document text (lowercase)
            keywords: List of keywords to match
        
        Returns:
            Score (number of keyword matches with weights)
        """
        score = 0.0
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            
            # Count occurrences
            count = text.count(keyword_lower)
            
            if count > 0:
                # First match gives full point, additional matches give diminishing returns
                score += 1.0 + (min(count - 1, 3) * 0.2)
        
        return score
    
    def get_document_type_info(self, document_type: str) -> Dict:
        """
        Get metadata about a document type
        
        Args:
            document_type: Type of document
        
        Returns:
            Dictionary with document type configuration
        """
        return self.document_types.get(document_type, {})


def main():
    """Test document classifier"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python document_classifier.py <path_to_document>")
        sys.exit(1)
    
    doc_path = sys.argv[1]
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    classifier = DocumentClassifier()
    
    # Classify based on extension
    file_ext = Path(doc_path).suffix.lower()
    
    if file_ext == '.pdf':
        doc_type, confidence = classifier.classify_pdf(doc_path)
    elif file_ext in ['.csv', '.xlsx', '.xls']:
        doc_type, confidence = classifier.classify_csv(doc_path)
    else:
        print(f"Unsupported file type: {file_ext}")
        sys.exit(1)
    
    print("\n" + "="*80)
    print("CLASSIFICATION RESULTS")
    print("="*80)
    print(f"\nDocument: {doc_path}")
    print(f"Classified as: {doc_type}")
    print(f"Confidence: {confidence:.2%}")
    
    if doc_type != "unknown":
        info = classifier.get_document_type_info(doc_type)
        print(f"\nDocument Type Info:")
        print(f"  Activity Type: {info.get('activity_type')}")
        print(f"  Scope: {info.get('scope')}")
        print(f"  Keywords: {', '.join(info.get('keywords', []))}")


if __name__ == "__main__":
    main()
