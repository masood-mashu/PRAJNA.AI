"""
PRAJÑĀ — Common/shared Pydantic models.
Evidence, XAI, query/response wrappers.
"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


# ─── XAI: Explainability wrapper (§12 of spec) ───

class BiasIndicator(BaseModel):
    """Flags potential biases in the analysis."""
    reporting_bias_flag: bool = False
    note: str = ""


class XAIExplanation(BaseModel):
    """
    Structured explanation object — every answer from PRAJÑĀ carries this.
    Per spec §12: claim, why, evidence, confidence, alternatives, bias.
    """
    claim: str
    why: str = ""
    evidence: list[str] = []  # FIR IDs, node IDs, record references
    confidence: float = 0.0
    confidence_basis: str = ""
    historical_examples: list[str] = []
    supporting_stats: dict[str, Any] = {}
    alternative_hypotheses: list[str] = []
    bias_indicators: Optional[BiasIndicator] = None


# ─── Query / Response ───

class AskRequest(BaseModel):
    """Natural language query from an officer."""
    query: str
    lang: str = "en"  # "en", "kn", "mixed"
    session_id: Optional[str] = None


class AskResponse(BaseModel):
    """Response to a natural language query."""
    answer: str
    answer_kn: Optional[str] = None  # Kannada translation if applicable
    evidence: list[str] = []
    confidence: float = 0.0
    explanation: Optional[XAIExplanation] = None
    # Visualization specs for the frontend
    graph: Optional[Any] = None  # SubGraph if graph data
    map_data: Optional[Any] = None  # GeoJSON if spatial data
    table_data: Optional[Any] = None  # Tabular data if aggregate
    suggestions: list[str] = []  # Follow-up suggestions
    query_type: str = ""  # "sql", "cypher", "vector", "hybrid"
    generated_query: str = ""  # The SQL/Cypher that was executed (for transparency)


class VoiceAskRequest(BaseModel):
    """Voice query (audio file upload)."""
    audio_url: str
    lang: str = "auto"


class VoiceAskResponse(BaseModel):
    """Voice query response."""
    transcript: str
    answer: AskResponse
    tts_audio_url: Optional[str] = None


# ─── Entity ───

class EntityLookup(BaseModel):
    """Entity detail response."""
    id: str
    type: str  # Person, Vehicle, Phone, Case
    properties: dict[str, Any] = {}
    provenance: list[str] = []  # Which FIRs assert this entity's properties
    linked_cases: int = 0


class EntityLinks(BaseModel):
    """Entity's connections in the graph."""
    entity: EntityLookup
    links: Any = None  # SubGraph
    total_connections: int = 0


# ─── Pattern / Similarity ───

class SimilarCase(BaseModel):
    """A case with similar MO (Crime DNA match)."""
    case_id: int
    crime_no: str
    similarity_score: float
    mo_text: str
    crime_type: str
    district: str
    date: str
    status: str


class PatternResult(BaseModel):
    """Result of Crime DNA / serial-offender search."""
    query_case_id: int
    similar_cases: list[SimilarCase] = []
    pattern_summary: str = ""
    serial_likelihood: float = 0.0
    common_signature: list[str] = []  # Shared MO features


# ─── Geospatial ───

class HotspotZone(BaseModel):
    """A spatial hotspot zone."""
    zone_id: str
    center_lat: float
    center_lon: float
    radius_m: float
    intensity: float
    crime_type: str = ""
    case_count: int = 0
    significance: float = 0.0  # Gi* z-score
    geojson: Optional[Any] = None


class HotspotResponse(BaseModel):
    """Hotspot analysis response."""
    zones: list[HotspotZone] = []
    heatmap_geojson: Optional[Any] = None  # GeoJSON FeatureCollection for KDE
    gi_star_geojson: Optional[Any] = None  # GeoJSON for significant zones
    metadata: dict[str, Any] = {}


# ─── Reports ───

class ReportRequest(BaseModel):
    """Request for PDF report generation."""
    case_id: Optional[int] = None
    report_type: str = "case_summary"  # case_summary, investigation, analytics, executive
    district: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None


class ReportResponse(BaseModel):
    """PDF report generation response."""
    report_url: str
    report_type: str
    generated_at: str
    pages: int = 0
