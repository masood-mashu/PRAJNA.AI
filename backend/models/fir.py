"""
PRAJÑĀ — Pydantic models for FIR, Crime, Person, and related entities.
Maps to both the relational schema and graph schema.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from enum import Enum


class CaseCategory(str, Enum):
    FIR = "FIR"
    UDR = "UDR"
    ZERO_FIR = "Zero FIR"
    PAR = "PAR"


class CaseStatus(str, Enum):
    UNDER_INVESTIGATION = "Under Investigation"
    CHARGE_SHEETED = "Charge Sheeted"
    CLOSED = "Closed"
    UNDETECTED = "Undetected"


class GravityOffence(str, Enum):
    HEINOUS = "Heinous"
    NON_HEINOUS = "Non-Heinous"


class Gender(str, Enum):
    MALE = "M"
    FEMALE = "F"
    TRANSGENDER = "T"


class PersonRole(str, Enum):
    ACCUSED = "accused"
    VICTIM = "victim"
    WITNESS = "witness"
    COMPLAINANT = "complainant"


# ─── Core Models ───

class Station(BaseModel):
    """Police station."""
    id: int
    name: str
    district_id: int
    district_name: str = ""
    lat: Optional[float] = None
    lon: Optional[float] = None


class CaseMaster(BaseModel):
    """FIR/Case record — the central entity."""
    case_id: int
    crime_no: str
    case_no: str
    registered_date: str
    io_id: int  # Investigating Officer
    station_id: int
    category_id: int
    gravity_id: int
    crime_head_id: int
    crime_sub_head_id: int
    status_id: int
    court_id: int
    incident_from: str
    incident_to: str
    info_received: str
    lat: float
    lon: float
    brief_facts: str  # MO text, mixed Kannada/English


class Person(BaseModel):
    """Accused, victim, witness, or complainant."""
    id: int
    name: str
    age: Optional[int] = None
    gender: Optional[str] = None


class FIRPersonRole(BaseModel):
    """Links a person to a case with a role."""
    case_id: int
    person_id: int
    role: PersonRole


class CrimeHead(BaseModel):
    """Major crime category."""
    id: int
    name: str


class CrimeSubHead(BaseModel):
    """Minor crime category under a crime head."""
    id: int
    head_id: int
    name: str


class ActSection(BaseModel):
    """Act and section applied to a case."""
    case_id: int
    act_code: str
    section_code: str


class Arrest(BaseModel):
    """Arrest or surrender record."""
    id: int
    case_id: int
    arrest_type: int  # 1=arrest, 2=surrender
    arrest_date: str
    accused_id: int


class Chargesheet(BaseModel):
    """Chargesheet filing details."""
    id: int
    case_id: int
    cs_date: str
    cs_type: str
    officer_id: int


class Employee(BaseModel):
    """Police officer."""
    id: int
    district_id: int
    unit_id: int
    rank_id: int
    designation_id: int
    kgid: str
    first_name: str
    dob: str
    gender_id: int


# ─── Response Models ───

class CaseDetail(BaseModel):
    """Full case detail for API responses."""
    case: CaseMaster
    station: Optional[Station] = None
    crime_head: Optional[str] = None
    crime_sub_head: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    complainants: list[Person] = []
    victims: list[Person] = []
    accused: list[Person] = []
    sections: list[str] = []
    arrests: list[Arrest] = []
    chargesheet: Optional[Chargesheet] = None
