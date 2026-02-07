"""
Configuration and Constants for ESG Ingestion Pipeline
"""

import os
from pathlib import Path
from typing import Dict, List


# ========================================
# PATHS AND DIRECTORIES
# ========================================

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
EVIDENCE_DIR = DATA_DIR / "evidence"
FACTORS_DIR = DATA_DIR / "emission_factors"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for directory in [DATA_DIR, UPLOADS_DIR, PROCESSED_DIR, EVIDENCE_DIR, FACTORS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


# ========================================
# GEMINI API CONFIGURATION
# ========================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-1.5-pro"  # or "gemini-1.5-flash" for faster processing
GEMINI_TEMPERATURE = 0.1  # Low temperature for deterministic extraction
GEMINI_MAX_RETRIES = 3


# ========================================
# DOCUMENT CLASSIFICATION
# ========================================

DOCUMENT_TYPES = {
    "electricity_bill": {
        "keywords": ["electricity", "power", "energy", "kwh", "discom", "power supply"],
        "activity_type": "electricity",
        "scope": "scope_2"
    },
    "fuel_invoice": {
        "keywords": ["diesel", "petrol", "fuel", "petroleum", "filling station", "pump"],
        "activity_type": "diesel",  # Will be refined by extraction
        "scope": "scope_1"
    },
    "travel_invoice": {
        "keywords": ["flight", "airline", "ticket", "booking", "pnr", "travel"],
        "activity_type": "flight",
        "scope": "scope_3"
    },
    "freight_note": {
        "keywords": ["freight", "cargo", "shipment", "transport", "logistics", "delivery"],
        "activity_type": "freight",
        "scope": "scope_3"
    },
    "waste_manifest": {
        "keywords": ["waste", "disposal", "hazardous", "recycling", "landfill"],
        "activity_type": "waste",
        "scope": "scope_3"
    },
    "water_bill": {
        "keywords": ["water", "municipal", "corporation", "water supply"],
        "activity_type": "water",
        "scope": "scope_3"
    },
    "lpg_invoice": {
        "keywords": ["lpg", "liquefied petroleum gas", "gas cylinder"],
        "activity_type": "lpg",
        "scope": "scope_1"
    },
}


# ========================================
# UNIT NORMALIZATION MAPPINGS
# ========================================

UNIT_CONVERSIONS = {
    # Energy
    "kwh": "kWh",
    "mwh": "MWh",
    "gwh": "GWh",
    "units": "kWh",  # Common in Indian electricity bills
    
    # Volume
    "ltr": "litre",
    "l": "litre",
    "ml": "ml",
    "liters": "litre",
    "litres": "litre",
    "gallon": "gallon",
    "gal": "gallon",
    
    # Weight/Mass
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "tonne": "tonne",
    "ton": "tonne",
    "tonnes": "tonne",
    "tons": "tonne",
    "mt": "tonne",  # Metric tonne
    "g": "g",
    "gram": "g",
    "grams": "g",
    
    # Distance
    "km": "km",
    "kilometer": "km",
    "kilometers": "km",
    "kilometres": "km",
    "mile": "mile",
    "miles": "mile",
    "m": "m",
    "meter": "m",
    "meters": "m",
    
    # Cubic meters
    "m3": "m³",
    "cu m": "m³",
    "cubic meter": "m³",
    "cubic meters": "m³",
}

# Conversion factors to base units
UNIT_CONVERSION_FACTORS = {
    # Energy to kWh
    "MWh": 1000,
    "GWh": 1000000,
    
    # Volume to litre
    "ml": 0.001,
    "gallon": 3.78541,
    
    # Mass to kg
    "g": 0.001,
    "tonne": 1000,
    "mt": 1000,
    
    # Distance to km
    "m": 0.001,
    "mile": 1.60934,
}


# ========================================
# INDIAN STATES (for geographic mapping)
# ========================================

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"
]

# Common abbreviations and variations
STATE_ABBREVIATIONS = {
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CG": "Chhattisgarh",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "HP": "Himachal Pradesh",
    "JH": "Jharkhand",
    "KA": "Karnataka",
    "KL": "Kerala",
    "MP": "Madhya Pradesh",
    "MH": "Maharashtra",
    "MN": "Manipur",
    "ML": "Meghalaya",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OD": "Odisha",
    "PB": "Punjab",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TS": "Telangana",
    "TR": "Tripura",
    "UP": "Uttar Pradesh",
    "UK": "Uttarakhand",
    "WB": "West Bengal",
    "DL": "Delhi",
}


# ========================================
# CONFIDENCE THRESHOLDS
# ========================================

CONFIDENCE_THRESHOLD_AUTO_ACCEPT = 0.85  # Auto-accept if confidence >= this
CONFIDENCE_THRESHOLD_SUGGEST = 0.60       # Suggest to user if confidence >= this
CONFIDENCE_THRESHOLD_REJECT = 0.40        # Reject if confidence < this


# ========================================
# VALIDATION RANGES (for anomaly detection)
# ========================================

VALIDATION_RANGES = {
    "electricity": {
        "min_kwh": 0.1,
        "max_kwh": 1000000,  # 1 GWh per bill
        "typical_min": 100,
        "typical_max": 100000,
    },
    "diesel": {
        "min_litres": 0.1,
        "max_litres": 100000,
        "typical_min": 10,
        "typical_max": 10000,
    },
    "petrol": {
        "min_litres": 0.1,
        "max_litres": 50000,
        "typical_min": 5,
        "typical_max": 5000,
    },
    "water": {
        "min_litres": 1,
        "max_litres": 10000000,
        "typical_min": 1000,
        "typical_max": 1000000,
    },
}


# ========================================
# GEMINI PROMPTS (for extraction)
# ========================================

EXTRACTION_PROMPT_TEMPLATE = """
You are an expert ESG data extraction system. Analyze this document and extract ALL relevant activity data.

Document Type: {document_type}

Extract the following information in JSON format:

1. **activity_type**: The type of activity (electricity, diesel, petrol, natural_gas, freight, flight, waste, water, lpg, cng, coal)
2. **quantity**: The numerical amount consumed/used
3. **unit**: The unit of measurement (kWh, litre, kg, km, etc.)
4. **date**: The bill/invoice date or consumption date (YYYY-MM-DD format)
5. **period_start**: Start date of billing period if applicable (YYYY-MM-DD)
6. **period_end**: End date of billing period if applicable (YYYY-MM-DD)
7. **region_state**: Indian state (full name, not abbreviation)
8. **region_city**: City if mentioned
9. **supplier_name**: Company/vendor name providing the service
10. **notes**: Any additional relevant details
11. **confidence_score**: Your confidence in this extraction (0.0 to 1.0)

CRITICAL RULES:
- Extract ONLY what is explicitly present in the document
- For dates, use YYYY-MM-DD format
- For states, use full names (e.g., "Maharashtra" not "MH")
- If multiple items exist, return as an array
- confidence_score should reflect extraction certainty
- If a field is not found, use null

Return JSON in this format:
{{
    "activities": [
        {{
            "activity_type": "...",
            "quantity": ...,
            "unit": "...",
            "date": "...",
            "period_start": "...",
            "period_end": "...",
            "region_state": "...",
            "region_city": "...",
            "supplier_name": "...",
            "notes": "...",
            "confidence_score": ...
        }}
    ]
}}
"""


CSV_EXTRACTION_COLUMNS = {
    # Standard column name mappings
    "mandatory": ["activity_type", "quantity", "unit", "date"],
    "optional": [
        "period_start", "period_end", "region_state", "region_city",
        "supplier_name", "notes", "scope"
    ],
    # Common variations in CSV headers
    "aliases": {
        "type": "activity_type",
        "activity": "activity_type",
        "consumption_type": "activity_type",
        "amount": "quantity",
        "value": "quantity",
        "consumption": "quantity",
        "units": "unit",
        "measurement": "unit",
        "invoice_date": "date",
        "bill_date": "date",
        "consumption_date": "date",
        "state": "region_state",
        "city": "region_city",
        "vendor": "supplier_name",
        "supplier": "supplier_name",
        "remarks": "notes",
        "comments": "notes",
    }
}


# ========================================
# LOGGING CONFIGURATION
# ========================================

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        },
        "detailed": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "standard",
            "stream": "ext://sys.stdout",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "DEBUG",
            "formatter": "detailed",
            "filename": str(LOGS_DIR / "ingestion.log"),
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5,
        },
    },
    "loggers": {
        "": {  # Root logger
            "level": "DEBUG",
            "handlers": ["console", "file"],
        }
    },
}


# ========================================
# SUPPORTED FILE TYPES
# ========================================

SUPPORTED_PDF_EXTENSIONS = [".pdf"]
SUPPORTED_CSV_EXTENSIONS = [".csv", ".xlsx", ".xls"]
SUPPORTED_IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg"]

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
