# TerraRep Backend - ESG Ingestion Pipeline

A comprehensive, production-ready ingestion pipeline for ESG (Environmental, Social, Governance) data extraction and processing.

## Features

### 🚀 Core Capabilities
- **Multi-format Support**: PDF, CSV, Excel files
- **Intelligent Classification**: Automatic document type detection
- **AI-Powered Extraction**: Gemini Vision API for PDF data extraction
- **Canonical Data Model**: Unified activity schema for all ESG data
- **Audit Trail**: Complete evidence linking and traceability
- **Confidence Scoring**: Quality metrics at every extraction step

### 📊 Supported Document Types
- Electricity bills
- Fuel invoices (diesel, petrol, LPG, CNG)
- Travel invoices (flights, freight)
- Waste manifests
- Water bills
- Generic CSV uploads

## Architecture

```
terra-rep-backend/
├── models/                    # Data models
│   ├── activity_model.py     # Canonical activity schema
│   └── __init__.py
├── extractors/               # Extraction engines
│   ├── pdf_extractor.py     # Gemini-based PDF extraction
│   ├── csv_handler.py       # CSV/Excel processing
│   └── __init__.py
├── classifiers/             # Document classification
│   ├── document_classifier.py
│   └── __init__.py
├── config.py                # Configuration and constants
├── ingestion.py            # Main pipeline orchestrator
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Installation

### Prerequisites
- Python 3.9+
- Gemini API key (from Google AI Studio)
- Poppler (for PDF processing)

### Windows Setup
```powershell
# Install poppler for Windows
# Download from: https://github.com/oschwartz10612/poppler-windows/releases/
# Add to PATH

# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
$env:GEMINI_API_KEY = "your-gemini-api-key-here"
```

### Linux/Mac Setup
```bash
# Install poppler
sudo apt-get install poppler-utils  # Ubuntu/Debian
brew install poppler                 # macOS

# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
export GEMINI_API_KEY="your-gemini-api-key-here"
```

## Usage

### Basic Usage (Single File)
```python
from ingestion import IngestionPipeline

# Initialize pipeline
pipeline = IngestionPipeline()

# Ingest a file
result = pipeline.ingest_file("path/to/electricity_bill.pdf")

# Access extracted activities
for activity in result.activities:
    print(f"{activity.activity_type}: {activity.quantity} {activity.unit}")
```

### CLI Usage
```bash
# Process single file
python ingestion.py path/to/document.pdf

# Process multiple files
python ingestion.py file1.pdf file2.csv file3.xlsx --batch

# Verbose mode
python ingestion.py document.pdf --verbose
```

### CSV Template Generation
```python
from extractors.csv_handler import CSVHandler

handler = CSVHandler()
handler.export_template("activity_template.csv")
```

Or via CLI:
```bash
python extractors/csv_handler.py --template activity_template.csv
```

## Data Model

### Activity Record Structure
```python
{
    "activity_id": "uuid",
    "activity_type": "electricity | diesel | petrol | ...",
    "quantity": 1000.0,
    "unit": "kWh",
    "date": "2026-01-15",
    "period_start": "2026-01-01",
    "period_end": "2026-01-31",
    "region_country": "India",
    "region_state": "Maharashtra",
    "region_city": "Mumbai",
    "scope": "scope_2",
    "source": "bill",
    "source_document": "/path/to/evidence",
    "confidence_score": 0.95,
    "extraction_method": "gemini_vision",
    "supplier_name": "Power Company",
    "notes": "Monthly consumption"
}
```

## Configuration

Edit `config.py` to customize:
- **Paths**: Upload, processed, evidence directories
- **Gemini Settings**: Model, temperature, retries
- **Thresholds**: Confidence levels for auto-acceptance
- **Unit Conversions**: Custom unit mappings
- **Validation Ranges**: Anomaly detection thresholds

## Pipeline Workflow

```
1. File Upload & Validation
   ↓
2. Document Classification (keyword-based)
   ↓
3. Data Extraction
   ├─ PDF → Gemini Vision API
   └─ CSV → Pandas processing
   ↓
4. Activity Normalization
   ├─ Unit standardization
   ├─ Date parsing
   └─ Scope inference
   ↓
5. Validation & Quality Checks
   ↓
6. Evidence Storage
   ↓
7. Results Packaging (JSON)
```

## API Reference

### IngestionPipeline

**Main Methods:**
- `ingest_file(file_path: str) -> ExtractionResult`
- `ingest_batch(file_paths: List[str]) -> List[ExtractionResult]`
- `get_statistics() -> Dict`

### PDFExtractor

**Main Methods:**
- `extract_from_pdf(pdf_path: str, document_type: str) -> ExtractionResult`

### CSVHandler

**Main Methods:**
- `extract_from_csv(csv_path: str) -> ExtractionResult`
- `export_template(output_path: str)`

### DocumentClassifier

**Main Methods:**
- `classify_pdf(pdf_path: str) -> Tuple[str, float]`
- `classify_csv(csv_path: str) -> Tuple[str, float]`

## Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=. --cov-report=html

# Specific test
pytest tests/test_ingestion.py -v
```

## Logging

Logs are stored in `logs/ingestion.log` with rotation (10MB per file, 5 backups).

**Log Levels:**
- DEBUG: Detailed extraction steps
- INFO: Pipeline progress
- WARNING: Data quality issues
- ERROR: Extraction failures

## Error Handling

The pipeline includes comprehensive error handling:
- File validation (size, format, existence)
- Extraction retries (3 attempts)
- Graceful degradation (partial results on failure)
- Detailed error messages in results

## Data Storage

```
data/
├── uploads/      # Temporary upload location
├── processed/    # Extraction results (JSON)
├── evidence/     # Original documents (audit trail)
└── emission_factors/  # Factor library (future)
```

## Performance

**Benchmarks** (approximate):
- PDF extraction: 5-15 seconds per page
- CSV processing: < 1 second for 1000 rows
- Classification: < 1 second per document

**Optimization Tips:**
- Use Gemini Flash model for faster processing
- Batch process multiple files
- Enable caching for repeated documents

## Roadmap

### Phase 2 Features
- [ ] Real-time emissions calculation
- [ ] Factor library integration
- [ ] REST API endpoints
- [ ] Database persistence
- [ ] Advanced normalization engine
- [ ] Multi-language support
- [ ] OCR fallback for image PDFs
- [ ] Cloud storage integration

## Troubleshooting

### Common Issues

**"Gemini API key not provided"**
- Set `GEMINI_API_KEY` environment variable
- Or pass directly: `PDFExtractor(api_key="your-key")`

**"pdf2image not available"**
- Install poppler utilities
- Falls back to PyMuPDF automatically

**"Unknown activity type"**
- Check CSV column naming (use aliases in config.py)
- Ensure activity_type values match enum

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions:
- Create an issue on GitHub
- Contact: [Your contact info]

---

**Built for the ESG Hackathon 2026** 🌱
