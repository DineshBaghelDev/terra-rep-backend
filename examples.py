"""
Example usage and testing script for TerraRep Ingestion Pipeline
Demonstrates key features and usage patterns
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

def example_csv_processing():
    """Example 1: Process CSV file"""
    print("\n" + "="*80)
    print("EXAMPLE 1: CSV Processing")
    print("="*80)
    
    from extractors.csv_handler import CSVHandler
    
    handler = CSVHandler()
    
    # Check if sample file exists
    sample_file = Path("data/sample_activities.csv")
    
    if not sample_file.exists():
        print("Creating sample CSV file...")
        handler.export_template(str(sample_file))
    
    print(f"\nProcessing: {sample_file}")
    result = handler.extract_from_csv(str(sample_file))
    
    print(f"Success: {result.success}")
    print(f"Activities extracted: {len(result.activities)}")
    print(f"Confidence: {result.extraction_confidence:.1%}")
    
    # Show first activity
    if result.activities:
        activity = result.activities[0]
        print(f"\nFirst Activity:")
        print(f"  Type: {activity.activity_type}")
        print(f"  Quantity: {activity.quantity} {activity.unit}")
        print(f"  Date: {activity.date}")
        print(f"  State: {activity.region_state}")
        print(f"  Scope: {activity.scope}")


def example_document_classification():
    """Example 2: Document classification"""
    print("\n" + "="*80)
    print("EXAMPLE 2: Document Classification")
    print("="*80)
    
    from classifiers.document_classifier import DocumentClassifier
    
    classifier = DocumentClassifier()
    
    # Create a mock text document
    test_texts = [
        ("Sample electricity bill text kwh power energy consumption", "Electricity Bill"),
        ("Diesel fuel invoice petroleum filling station litre", "Fuel Invoice"),
        ("Flight ticket booking airline pnr passenger travel", "Travel Invoice"),
    ]
    
    for text, label in test_texts:
        doc_type, confidence = classifier._classify_text(text)
        print(f"\n{label}:")
        print(f"  Classified as: {doc_type}")
        print(f"  Confidence: {confidence:.1%}")


def example_activity_model():
    """Example 3: Working with Activity Model"""
    print("\n" + "="*80)
    print("EXAMPLE 3: Activity Model Usage")
    print("="*80)
    
    from models.activity_model import ActivityRecord, ActivityType, SourceType
    from datetime import datetime
    
    # Create an activity manually
    activity = ActivityRecord()
    activity.activity_type = ActivityType.ELECTRICITY
    activity.quantity = 1500.0
    activity.unit = "kWh"
    activity.date = datetime(2026, 1, 15)
    activity.region_country = "India"
    activity.region_state = "Maharashtra"
    activity.region_city = "Mumbai"
    activity.supplier_name = "BEST Power"
    activity.source = SourceType.BILL
    activity.confidence_score = 0.95
    
    # Infer scope
    activity.infer_scope()
    
    # Validate
    issues = activity.validate()
    
    print("\nCreated Activity:")
    print(f"  ID: {activity.activity_id}")
    print(f"  Type: {activity.activity_type}")
    print(f"  Amount: {activity.quantity} {activity.unit}")
    print(f"  Date: {activity.date.strftime('%Y-%m-%d')}")
    print(f"  Location: {activity.region_city}, {activity.region_state}")
    print(f"  Scope: {activity.scope}")
    print(f"  Validation: {'✓ OK' if not issues else f'Issues: {issues}'}")
    
    # Convert to dict
    activity_dict = activity.to_dict()
    print(f"\nSerialized to dict with {len(activity_dict)} fields")


def example_full_pipeline():
    """Example 4: Full ingestion pipeline"""
    print("\n" + "="*80)
    print("EXAMPLE 4: Full Ingestion Pipeline")
    print("="*80)
    
    from ingestion import IngestionPipeline
    
    # Check for sample file
    sample_file = Path("data/sample_activities.csv")
    
    if not sample_file.exists():
        print("Sample file not found. Run setup.py first.")
        return
    
    # Initialize pipeline
    pipeline = IngestionPipeline()
    
    print(f"\nProcessing: {sample_file}")
    result = pipeline.ingest_file(str(sample_file))
    
    print(f"\nResults:")
    print(f"  Document Type: {result.document_type}")
    print(f"  Success: {result.success}")
    print(f"  Activities: {len(result.activities)}")
    print(f"  Confidence: {result.extraction_confidence:.1%}")
    print(f"  Extraction Method: {result.extraction_method}")
    
    if result.warnings:
        print(f"  Warnings: {len(result.warnings)}")
    
    if result.errors:
        print(f"  Errors: {result.errors}")
    
    # Show activity summary by type
    if result.activities:
        from collections import Counter
        activity_types = Counter(act.activity_type.value for act in result.activities)
        
        print(f"\nActivity Breakdown:")
        for act_type, count in activity_types.items():
            print(f"  {act_type}: {count}")
    
    # Statistics
    stats = pipeline.get_statistics()
    print(f"\nPipeline Statistics: {stats}")


def example_batch_processing():
    """Example 5: Batch processing"""
    print("\n" + "="*80)
    print("EXAMPLE 5: Batch Processing")
    print("="*80)
    
    from ingestion import IngestionPipeline
    
    # Create multiple sample files if needed
    sample_file = Path("data/sample_activities.csv")
    
    if not sample_file.exists():
        print("Sample files not found. Run setup.py first.")
        return
    
    # For demo, process same file multiple times
    files = [str(sample_file)] * 3
    
    pipeline = IngestionPipeline()
    
    print(f"\nProcessing {len(files)} files in batch...")
    results = pipeline.ingest_batch(files)
    
    print(f"\nBatch Results:")
    total_activities = 0
    successful = 0
    
    for i, result in enumerate(results, 1):
        status = "✓" if result.success else "✗"
        print(f"  File {i}: {status} - {len(result.activities)} activities")
        if result.success:
            successful += 1
            total_activities += len(result.activities)
    
    print(f"\nSummary:")
    print(f"  Total files: {len(results)}")
    print(f"  Successful: {successful}")
    print(f"  Total activities: {total_activities}")


def example_csv_template_generation():
    """Example 6: Generate CSV template"""
    print("\n" + "="*80)
    print("EXAMPLE 6: CSV Template Generation")
    print("="*80)
    
    from extractors.csv_handler import CSVHandler
    
    handler = CSVHandler()
    
    output_file = "custom_template.csv"
    handler.export_template(output_file)
    
    print(f"\nTemplate generated: {output_file}")
    print("\nYou can now:")
    print("  1. Open in Excel or any CSV editor")
    print("  2. Fill in your ESG activity data")
    print("  3. Process with: python ingestion.py custom_template.csv")


def check_environment():
    """Check if environment is properly set up"""
    print("\n" + "="*80)
    print("ENVIRONMENT CHECK")
    print("="*80)
    
    # Check API key
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key and api_key != "your_gemini_api_key_here":
        print("✓ GEMINI_API_KEY is set")
    else:
        print("✗ GEMINI_API_KEY not configured")
        print("  Set with: export GEMINI_API_KEY=your-key")
    
    # Check directories
    dirs = ["data", "logs", "data/uploads", "data/processed"]
    for dir_path in dirs:
        if Path(dir_path).exists():
            print(f"✓ {dir_path}/ exists")
        else:
            print(f"✗ {dir_path}/ missing (run setup.py)")
    
    # Check dependencies
    try:
        import pandas
        print("✓ pandas installed")
    except ImportError:
        print("✗ pandas missing")
    
    try:
        import PyPDF2
        print("✓ PyPDF2 installed")
    except ImportError:
        print("✗ PyPDF2 missing")
    
    try:
        import google.generativeai
        print("✓ google-generativeai installed")
    except ImportError:
        print("✗ google-generativeai missing")


def main():
    """Run all examples"""
    print("\n" + "="*80)
    print("TerraRep Backend - Example Usage & Testing")
    print("="*80)
    
    # Check environment first
    check_environment()
    
    # Run examples
    try:
        example_csv_processing()
        example_document_classification()
        example_activity_model()
        example_csv_template_generation()
        example_full_pipeline()
        example_batch_processing()
        
        print("\n" + "="*80)
        print("ALL EXAMPLES COMPLETED SUCCESSFULLY! ✓")
        print("="*80)
        print("\nNext steps:")
        print("  1. Review the output above")
        print("  2. Check data/processed/ for JSON results")
        print("  3. See QUICKSTART.md for more usage patterns")
        print("  4. Read README.md for full documentation")
        
    except Exception as e:
        print(f"\n✗ Error running examples: {str(e)}")
        print("\nMake sure you've run setup.py first:")
        print("  python setup.py")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
