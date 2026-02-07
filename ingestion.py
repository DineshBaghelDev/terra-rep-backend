"""
Main Ingestion Pipeline - Orchestrates document processing
Coordinates: Classification -> Extraction -> Normalization -> Validation
"""

import logging
import logging.config
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import shutil

# Import pipeline components
from classifiers.document_classifier import DocumentClassifier
from extractors.pdf_extractor import PDFExtractor
from extractors.csv_handler import CSVHandler
from models.activity_model import ExtractionResult, ActivityRecord
from config import (
    UPLOADS_DIR,
    PROCESSED_DIR,
    EVIDENCE_DIR,
    SUPPORTED_PDF_EXTENSIONS,
    SUPPORTED_CSV_EXTENSIONS,
    MAX_FILE_SIZE_BYTES,
    LOGGING_CONFIG,
)

# Configure logging
logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)


class IngestionPipeline:
    """
    Main Ingestion Pipeline Orchestrator
    
    Workflow:
    1. File upload and validation
    2. Document classification
    3. Data extraction (PDF/CSV specific)
    4. Activity normalization and validation
    5. Evidence storage and linking
    6. Results packaging
    
    Features:
    - Multi-format support (PDF, CSV, Excel)
    - Automatic document type detection
    - Confidence scoring at every step
    - Complete audit trail
    - Error handling and recovery
    """
    
    def __init__(self):
        """Initialize ingestion pipeline"""
        logger.info("Initializing IngestionPipeline")
        
        # Initialize components
        self.classifier = DocumentClassifier()
        self.pdf_extractor = PDFExtractor()
        self.csv_handler = CSVHandler()
        
        # Statistics
        self.stats = {
            "files_processed": 0,
            "activities_extracted": 0,
            "errors": 0,
        }
        
        logger.info("IngestionPipeline initialized successfully")
    
    def ingest_file(self, file_path: str) -> ExtractionResult:
        """
        Main entry point: Ingest a single file
        
        Args:
            file_path: Path to file to ingest
        
        Returns:
            ExtractionResult with all extracted activities
        """
        logger.info("=" * 80)
        logger.info(f"Starting ingestion: {file_path}")
        logger.info("=" * 80)
        
        result = ExtractionResult()
        result.document_path = file_path
        
        try:
            # 1. Validate file
            logger.info("Step 1: File validation")
            validation_error = self._validate_file(file_path)
            if validation_error:
                result.success = False
                result.errors.append(validation_error)
                return result
            
            # 2. Classify document
            logger.info("Step 2: Document classification")
            document_type, classification_confidence = self._classify_document(file_path)
            result.document_type = document_type
            
            if document_type == "unknown":
                result.warnings.append("Could not classify document type, attempting generic extraction")
            
            # 3. Extract data based on file type
            logger.info(f"Step 3: Data extraction (type: {document_type})")
            extraction_result = self._extract_data(file_path, document_type)
            
            # Merge extraction results
            result.activities = extraction_result.activities
            result.extraction_confidence = extraction_result.extraction_confidence
            result.extraction_method = extraction_result.extraction_method
            result.success = extraction_result.success
            result.errors.extend(extraction_result.errors)
            result.warnings.extend(extraction_result.warnings)
            result.raw_extraction = extraction_result.raw_extraction
            
            if not result.success:
                return result
            
            # 4. Post-process activities
            logger.info("Step 4: Activity post-processing")
            self._post_process_activities(result.activities)
            
            # 5. Store evidence
            logger.info("Step 5: Evidence storage")
            evidence_path = self._store_evidence(file_path, result.document_id)
            
            # Update activities with evidence path
            for activity in result.activities:
                activity.source_document = evidence_path
            
            # 6. Save results
            logger.info("Step 6: Saving results")
            self._save_results(result)
            
            # Update stats
            self.stats["files_processed"] += 1
            self.stats["activities_extracted"] += len(result.activities)
            
            logger.info(f"Ingestion completed successfully: {len(result.activities)} activities extracted")
        
        except Exception as e:
            logger.error(f"Fatal error during ingestion: {str(e)}", exc_info=True)
            result.success = False
            result.errors.append(f"Fatal error: {str(e)}")
            self.stats["errors"] += 1
        
        return result
    
    def ingest_batch(self, file_paths: List[str]) -> List[ExtractionResult]:
        """
        Ingest multiple files in batch
        
        Args:
            file_paths: List of file paths to process
        
        Returns:
            List of ExtractionResult objects
        """
        logger.info(f"Starting batch ingestion of {len(file_paths)} files")
        
        results = []
        
        for file_path in file_paths:
            try:
                result = self.ingest_file(file_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {str(e)}")
                # Create error result
                error_result = ExtractionResult(
                    document_path=file_path,
                    success=False,
                    errors=[str(e)]
                )
                results.append(error_result)
        
        logger.info(f"Batch ingestion completed: {len(results)} files processed")
        return results
    
    def _validate_file(self, file_path: str) -> Optional[str]:
        """
        Validate file exists and meets requirements
        
        Args:
            file_path: Path to file
        
        Returns:
            Error message if validation fails, None if success
        """
        path = Path(file_path)
        
        # Check existence
        if not path.exists():
            return f"File not found: {file_path}"
        
        # Check file size
        file_size = path.stat().st_size
        if file_size > MAX_FILE_SIZE_BYTES:
            return f"File too large: {file_size / (1024*1024):.1f} MB (max: {MAX_FILE_SIZE_BYTES / (1024*1024):.0f} MB)"
        
        if file_size == 0:
            return "File is empty"
        
        # Check extension
        ext = path.suffix.lower()
        supported_extensions = SUPPORTED_PDF_EXTENSIONS + SUPPORTED_CSV_EXTENSIONS
        
        if ext not in supported_extensions:
            return f"Unsupported file type: {ext} (supported: {', '.join(supported_extensions)})"
        
        logger.info(f"File validation passed: {file_size / 1024:.1f} KB")
        return None
    
    def _classify_document(self, file_path: str) -> tuple:
        """
        Classify document type
        
        Args:
            file_path: Path to file
        
        Returns:
            Tuple of (document_type, confidence)
        """
        ext = Path(file_path).suffix.lower()
        
        if ext in SUPPORTED_PDF_EXTENSIONS:
            return self.classifier.classify_pdf(file_path)
        elif ext in SUPPORTED_CSV_EXTENSIONS:
            return self.classifier.classify_csv(file_path)
        else:
            return "unknown", 0.0
    
    def _extract_data(self, file_path: str, document_type: str) -> ExtractionResult:
        """
        Extract data based on file type
        
        Args:
            file_path: Path to file
            document_type: Classified document type
        
        Returns:
            ExtractionResult
        """
        ext = Path(file_path).suffix.lower()
        
        if ext in SUPPORTED_PDF_EXTENSIONS:
            return self.pdf_extractor.extract_from_pdf(file_path, document_type)
        elif ext in SUPPORTED_CSV_EXTENSIONS:
            return self.csv_handler.extract_from_csv(file_path)
        else:
            result = ExtractionResult()
            result.success = False
            result.errors.append(f"No extractor for file type: {ext}")
            return result
    
    def _post_process_activities(self, activities: List[ActivityRecord]):
        """
        Post-process extracted activities
        - Normalize units
        - Infer missing data
        - Quality checks
        
        Args:
            activities: List of ActivityRecord objects to process
        """
        for activity in activities:
            # Ensure scope is inferred if not set
            if not activity.scope:
                activity.infer_scope()
            
            # Normalize units (placeholder - detailed implementation in normalization engine)
            # This would be expanded in the actual normalization module
            
            # Set timestamps
            activity.updated_at = datetime.utcnow()
    
    def _store_evidence(self, original_path: str, document_id: str) -> str:
        """
        Store original document as evidence
        
        Args:
            original_path: Original file path
            document_id: Unique document ID
        
        Returns:
            Path to stored evidence file
        """
        original = Path(original_path)
        
        # Create evidence filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        evidence_filename = f"{timestamp}_{document_id}{original.suffix}"
        evidence_path = EVIDENCE_DIR / evidence_filename
        
        # Copy file to evidence directory
        shutil.copy2(original, evidence_path)
        
        logger.info(f"Evidence stored: {evidence_path}")
        return str(evidence_path)
    
    def _save_results(self, result: ExtractionResult):
        """
        Save extraction results to disk
        
        Args:
            result: ExtractionResult to save
        """
        # Create output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{timestamp}_{result.document_id}_result.json"
        output_path = PROCESSED_DIR / output_filename
        
        # Save as JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2, default=str)
        
        logger.info(f"Results saved: {output_path}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get pipeline statistics"""
        return self.stats.copy()


def main():
    """CLI interface for ingestion pipeline"""
    import sys
    import argparse
    
    # Configure logging for CLI
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Parse arguments
    parser = argparse.ArgumentParser(description="ESG Document Ingestion Pipeline")
    parser.add_argument("files", nargs="+", help="Files to ingest")
    parser.add_argument("--batch", action="store_true", help="Process as batch")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize pipeline
    pipeline = IngestionPipeline()
    
    # Process files
    if args.batch or len(args.files) > 1:
        results = pipeline.ingest_batch(args.files)
    else:
        results = [pipeline.ingest_file(args.files[0])]
    
    # Print summary
    print("\n" + "=" * 80)
    print("INGESTION SUMMARY")
    print("=" * 80)
    
    total_activities = 0
    successful = 0
    failed = 0
    
    for result in results:
        if result.success:
            successful += 1
            total_activities += len(result.activities)
        else:
            failed += 1
        
        print(f"\nFile: {Path(result.document_path).name}")
        print(f"  Type: {result.document_type}")
        print(f"  Status: {'✓ Success' if result.success else '✗ Failed'}")
        print(f"  Activities: {len(result.activities)}")
        print(f"  Confidence: {result.extraction_confidence:.1%}")
        
        if result.errors:
            print(f"  Errors: {', '.join(result.errors)}")
        if result.warnings:
            print(f"  Warnings: {len(result.warnings)}")
    
    print("\nOverall Statistics:")
    print(f"  Files processed: {len(results)}")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Total activities extracted: {total_activities}")
    
    stats = pipeline.get_statistics()
    print(f"\nPipeline Stats: {stats}")


if __name__ == "__main__":
    main()




