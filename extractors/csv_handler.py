"""
CSV Handler - Processes CSV/Excel files with activity data
"""

import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
import csv

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.activity_model import ActivityRecord, ActivityType, SourceType, EmissionScope, ExtractionResult
from config import CSV_EXTRACTION_COLUMNS, CONFIDENCE_THRESHOLD_AUTO_ACCEPT


logger = logging.getLogger(__name__)


class CSVHandler:
    """
    Processes CSV and Excel files containing ESG activity data
    
    Features:
    - Flexible column mapping (handles various column naming conventions)
    - Data validation and quality checks
    - Batch processing of multiple activities
    - Supports both CSV and Excel formats
    """
    
    def __init__(self):
        """Initialize CSV handler"""
        self.mandatory_columns = CSV_EXTRACTION_COLUMNS["mandatory"]
        self.optional_columns = CSV_EXTRACTION_COLUMNS["optional"]
        self.column_aliases = CSV_EXTRACTION_COLUMNS["aliases"]
        
        logger.info("Initialized CSVHandler")
    
    def extract_from_csv(self, csv_path: str) -> ExtractionResult:
        """
        Extract activities from CSV file
        
        Args:
            csv_path: Path to CSV/Excel file
        
        Returns:
            ExtractionResult with extracted activities
        """
        logger.info(f"Starting extraction from CSV: {csv_path}")
        
        result = ExtractionResult(
            document_path=csv_path,
            document_type="csv_upload",
            extraction_method="csv_direct"
        )
        
        try:
            # Read file based on extension
            file_ext = Path(csv_path).suffix.lower()
            
            if file_ext == '.csv':
                df = pd.read_csv(csv_path)
            elif file_ext in ['.xlsx', '.xls']:
                df = pd.read_excel(csv_path)
            else:
                result.success = False
                result.errors.append(f"Unsupported file type: {file_ext}")
                return result
            
            logger.info(f"Read {len(df)} rows from file")
            
            # Normalize column names
            df = self._normalize_columns(df)
            
            # Validate required columns
            missing_columns = self._validate_columns(df)
            if missing_columns:
                result.success = False
                result.errors.append(f"Missing required columns: {', '.join(missing_columns)}")
                return result
            
            # Extract activities row by row
            activities = []
            
            for index, row in df.iterrows():
                try:
                    activity = self._create_activity_from_row(row, csv_path, index + 2)  # +2 for header and 1-indexing
                    
                    # Validate activity
                    issues = activity.validate()
                    if issues:
                        result.warnings.extend([f"Row {index + 2}: {issue}" for issue in issues])
                        activity.requires_user_confirmation = True
                    
                    activities.append(activity)
                
                except Exception as e:
                    logger.warning(f"Error processing row {index + 2}: {str(e)}")
                    result.warnings.append(f"Row {index + 2}: {str(e)}")
            
            result.activities = activities
            result.extraction_confidence = 1.0 if not result.warnings else 0.8
            
            logger.info(f"Extracted {len(activities)} activities from CSV")
        
        except Exception as e:
            logger.error(f"Error during CSV extraction: {str(e)}", exc_info=True)
            result.success = False
            result.errors.append(f"Extraction error: {str(e)}")
        
        return result
    
    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize column names using aliases
        
        Args:
            df: Input DataFrame
        
        Returns:
            DataFrame with normalized column names
        """
        # Create mapping of current columns to normalized names
        column_mapping = {}
        
        for col in df.columns:
            col_lower = col.lower().strip().replace(' ', '_')
            
            # Check if it's an alias
            if col_lower in self.column_aliases:
                column_mapping[col] = self.column_aliases[col_lower]
            # Check if it's already a standard name
            elif col_lower in self.mandatory_columns or col_lower in self.optional_columns:
                column_mapping[col] = col_lower
        
        # Rename columns
        df = df.rename(columns=column_mapping)
        
        logger.debug(f"Normalized columns: {list(df.columns)}")
        return df
    
    def _validate_columns(self, df: pd.DataFrame) -> List[str]:
        """
        Validate that required columns are present
        
        Args:
            df: DataFrame to validate
        
        Returns:
            List of missing required columns
        """
        missing = []
        
        for col in self.mandatory_columns:
            if col not in df.columns:
                missing.append(col)
        
        return missing
    
    def _create_activity_from_row(
        self, 
        row: pd.Series, 
        csv_path: str,
        row_number: int
    ) -> ActivityRecord:
        """
        Create ActivityRecord from CSV row
        
        Args:
            row: Pandas Series (row data)
            csv_path: Path to CSV file
            row_number: Row number in file (for reference)
        
        Returns:
            ActivityRecord object
        """
        activity = ActivityRecord()
        
        # Activity type
        if 'activity_type' in row and pd.notna(row['activity_type']):
            try:
                activity.activity_type = ActivityType(row['activity_type'].lower())
            except ValueError:
                logger.warning(f"Unknown activity type in row {row_number}: {row['activity_type']}")
                activity.validation_issues.append(f"Unknown activity type: {row['activity_type']}")
        
        # Quantity and unit
        if 'quantity' in row and pd.notna(row['quantity']):
            activity.quantity = float(row['quantity'])
        
        if 'unit' in row and pd.notna(row['unit']):
            activity.unit = str(row['unit'])
        
        # Dates
        if 'date' in row and pd.notna(row['date']):
            activity.date = self._parse_date(row['date'])
        
        if 'period_start' in row and pd.notna(row['period_start']):
            activity.period_start = self._parse_date(row['period_start'])
        
        if 'period_end' in row and pd.notna(row['period_end']):
            activity.period_end = self._parse_date(row['period_end'])
        
        # Geographic info
        activity.region_country = "India"
        
        if 'region_state' in row and pd.notna(row['region_state']):
            activity.region_state = str(row['region_state'])
        
        if 'region_city' in row and pd.notna(row['region_city']):
            activity.region_city = str(row['region_city'])
        
        # Supplier info
        if 'supplier_name' in row and pd.notna(row['supplier_name']):
            activity.supplier_name = str(row['supplier_name'])
        
        # Notes
        if 'notes' in row and pd.notna(row['notes']):
            activity.notes = str(row['notes'])
        
        # Scope (either provided or inferred)
        if 'scope' in row and pd.notna(row['scope']):
            try:
                activity.scope = EmissionScope(row['scope'].lower())
            except ValueError:
                activity.infer_scope()
        else:
            activity.infer_scope()
        
        # Source information
        activity.source = SourceType.CSV
        activity.source_document = csv_path
        activity.source_document_page = row_number
        activity.confidence_score = 0.95  # CSV data is generally reliable
        activity.extraction_method = "csv_direct"
        
        return activity
    
    def _parse_date(self, date_value: Any) -> datetime:
        """
        Parse date from various formats
        
        Args:
            date_value: Date value (could be string, datetime, etc.)
        
        Returns:
            datetime object
        """
        if pd.isna(date_value):
            return None
        
        # If already datetime
        if isinstance(date_value, datetime):
            return date_value
        
        # If pandas Timestamp
        if isinstance(date_value, pd.Timestamp):
            return date_value.to_pydatetime()
        
        # If string, try parsing
        if isinstance(date_value, str):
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
                    return datetime.strptime(date_value, fmt)
                except ValueError:
                    continue
        
        logger.warning(f"Could not parse date: {date_value}")
        return None
    
    def export_template(self, output_path: str):
        """
        Export a CSV template for users to fill in
        
        Args:
            output_path: Path to save template
        """
        # Create template with headers and sample data
        template_data = {
            "activity_type": ["electricity", "diesel", "freight"],
            "quantity": [1000, 500, 2500],
            "unit": ["kWh", "litre", "km"],
            "date": ["2026-01-15", "2026-01-20", "2026-01-25"],
            "region_state": ["Maharashtra", "Karnataka", "Tamil Nadu"],
            "region_city": ["Mumbai", "Bangalore", "Chennai"],
            "supplier_name": ["Power Company", "Fuel Station", "Logistics Co"],
            "notes": ["Office consumption", "Fleet vehicles", "Product delivery"],
        }
        
        df = pd.DataFrame(template_data)
        df.to_csv(output_path, index=False)
        
        logger.info(f"Exported CSV template to: {output_path}")
        print(f"CSV template exported to: {output_path}")


def main():
    """Test CSV handler"""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    handler = CSVHandler()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python csv_handler.py <path_to_csv>          - Extract from CSV")
        print("  python csv_handler.py --template <output>    - Generate template")
        sys.exit(1)
    
    if sys.argv[1] == '--template':
        output_path = sys.argv[2] if len(sys.argv) > 2 else "activity_template.csv"
        handler.export_template(output_path)
        sys.exit(0)
    
    csv_path = sys.argv[1]
    result = handler.extract_from_csv(csv_path)
    
    print("\n" + "="*80)
    print("EXTRACTION RESULTS")
    print("="*80)
    print(f"\nDocument: {result.document_path}")
    print(f"Success: {result.success}")
    print(f"Confidence: {result.extraction_confidence:.2%}")
    print(f"\nActivities extracted: {len(result.activities)}")
    
    for i, activity in enumerate(result.activities[:5], 1):  # Show first 5
        print(f"\n--- Activity {i} ---")
        print(f"Type: {activity.activity_type}")
        print(f"Quantity: {activity.quantity} {activity.unit}")
        print(f"Date: {activity.date}")
        print(f"State: {activity.region_state}")
        print(f"Scope: {activity.scope}")
    
    if len(result.activities) > 5:
        print(f"\n... and {len(result.activities) - 5} more activities")
    
    if result.errors:
        print(f"\nErrors: {result.errors}")
    if result.warnings:
        print(f"\nWarnings (first 5): {result.warnings[:5]}")


if __name__ == "__main__":
    main()
