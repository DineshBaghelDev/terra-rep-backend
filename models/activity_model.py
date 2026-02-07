"""
Canonical Activity Model - Core data structure for all ESG activities
Every data point in the system is converted to this unified schema
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
import uuid


class ActivityType(Enum):
    """Supported activity types"""
    ELECTRICITY = "electricity"
    DIESEL = "diesel"
    PETROL = "petrol"
    NATURAL_GAS = "natural_gas"
    FREIGHT = "freight"
    FLIGHT = "flight"
    WASTE = "waste"
    SPEND = "spend"
    WATER = "water"
    LPG = "lpg"
    CNG = "cng"
    COAL = "coal"


class EmissionScope(Enum):
    """GHG Protocol Emission Scopes"""
    SCOPE_1 = "scope_1"  # Direct emissions
    SCOPE_2 = "scope_2"  # Indirect emissions from purchased energy
    SCOPE_3 = "scope_3"  # All other indirect emissions


class SourceType(Enum):
    """Data source types"""
    BILL = "bill"
    INVOICE = "invoice"
    CSV = "csv"
    ESTIMATE = "estimate"
    ERP = "erp"
    MANUAL = "manual"


@dataclass
class ActivityRecord:
    """
    Canonical Activity Record - Universal data structure
    
    This abstraction allows:
    - Uniform emissions calculation
    - Framework-agnostic reporting
    - Reprocessing when factors change
    - Complete audit trail
    """
    
    # Core Identification
    activity_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    activity_type: ActivityType = None
    
    # Measurement
    quantity: float = 0.0
    unit: str = ""  # kWh, litre, kg, km, etc.
    
    # Temporal
    date: Optional[datetime] = None
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    
    # Geographic
    region_country: str = "India"
    region_state: Optional[str] = None
    region_city: Optional[str] = None
    
    # Classification
    scope: EmissionScope = None
    
    # Source & Evidence
    source: SourceType = None
    source_document: Optional[str] = None  # File path or document ID
    source_document_page: Optional[int] = None
    
    # Quality & Trust
    confidence_score: float = 0.0  # 0.0 to 1.0
    extraction_method: str = ""  # "gemini_vision", "csv_direct", "manual", etc.
    
    # Additional Context
    notes: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Supplier/Vendor Info (for Scope 3)
    supplier_name: Optional[str] = None
    supplier_category: Optional[str] = None
    
    # Processing Status
    is_validated: bool = False
    requires_user_confirmation: bool = False
    validation_issues: List[str] = field(default_factory=list)
    
    # Emissions Calculation (populated later)
    emissions_kg_co2e: Optional[float] = None
    emissions_factor_id: Optional[str] = None
    calculation_timestamp: Optional[datetime] = None
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/serialization"""
        return {
            "activity_id": self.activity_id,
            "activity_type": self.activity_type.value if self.activity_type else None,
            "quantity": self.quantity,
            "unit": self.unit,
            "date": self.date.isoformat() if self.date else None,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "region_country": self.region_country,
            "region_state": self.region_state,
            "region_city": self.region_city,
            "scope": self.scope.value if self.scope else None,
            "source": self.source.value if self.source else None,
            "source_document": self.source_document,
            "source_document_page": self.source_document_page,
            "confidence_score": self.confidence_score,
            "extraction_method": self.extraction_method,
            "notes": self.notes,
            "metadata": self.metadata,
            "supplier_name": self.supplier_name,
            "supplier_category": self.supplier_category,
            "is_validated": self.is_validated,
            "requires_user_confirmation": self.requires_user_confirmation,
            "validation_issues": self.validation_issues,
            "emissions_kg_co2e": self.emissions_kg_co2e,
            "emissions_factor_id": self.emissions_factor_id,
            "calculation_timestamp": self.calculation_timestamp.isoformat() if self.calculation_timestamp else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ActivityRecord':
        """Create ActivityRecord from dictionary"""
        # Convert string enums back to enum types
        if data.get('activity_type'):
            data['activity_type'] = ActivityType(data['activity_type'])
        if data.get('scope'):
            data['scope'] = EmissionScope(data['scope'])
        if data.get('source'):
            data['source'] = SourceType(data['source'])
        
        # Convert ISO strings back to datetime
        for date_field in ['date', 'period_start', 'period_end', 'calculation_timestamp', 'created_at', 'updated_at']:
            if data.get(date_field):
                data[date_field] = datetime.fromisoformat(data[date_field])
        
        return cls(**data)
    
    def validate(self) -> List[str]:
        """Validate activity record and return list of issues"""
        issues = []
        
        if not self.activity_type:
            issues.append("Missing activity_type")
        
        if self.quantity <= 0:
            issues.append("Invalid quantity: must be > 0")
        
        if not self.unit:
            issues.append("Missing unit")
        
        if not self.date and not self.period_start:
            issues.append("Missing date or period_start")
        
        if not self.source:
            issues.append("Missing source type")
        
        if not self.source_document:
            issues.append("Missing source_document reference")
        
        if self.confidence_score < 0 or self.confidence_score > 1:
            issues.append("Invalid confidence_score: must be between 0 and 1")
        
        self.validation_issues = issues
        return issues
    
    def infer_scope(self):
        """Automatically infer emission scope based on activity type"""
        scope_1_activities = {
            ActivityType.DIESEL, ActivityType.PETROL, ActivityType.NATURAL_GAS,
            ActivityType.LPG, ActivityType.CNG, ActivityType.COAL
        }
        scope_2_activities = {ActivityType.ELECTRICITY}
        
        if self.activity_type in scope_1_activities:
            self.scope = EmissionScope.SCOPE_1
        elif self.activity_type in scope_2_activities:
            self.scope = EmissionScope.SCOPE_2
        else:
            self.scope = EmissionScope.SCOPE_3
        
        return self.scope


@dataclass
class ExtractionResult:
    """Result from document extraction process"""
    
    document_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    document_type: str = ""  # "electricity_bill", "fuel_invoice", etc.
    document_path: str = ""
    
    # Extracted activities
    activities: List[ActivityRecord] = field(default_factory=list)
    
    # Extraction metadata
    extraction_confidence: float = 0.0
    extraction_method: str = ""  # "gemini_vision", "csv", etc.
    extraction_timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Processing status
    success: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Raw extracted data for audit
    raw_extraction: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "document_id": self.document_id,
            "document_type": self.document_type,
            "document_path": self.document_path,
            "activities": [activity.to_dict() for activity in self.activities],
            "extraction_confidence": self.extraction_confidence,
            "extraction_method": self.extraction_method,
            "extraction_timestamp": self.extraction_timestamp.isoformat(),
            "success": self.success,
            "errors": self.errors,
            "warnings": self.warnings,
            "raw_extraction": self.raw_extraction,
        }
