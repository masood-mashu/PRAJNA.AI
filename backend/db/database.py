"""
PRAJNA - Database layer
Loads all synthetic CSV data into SQLite for fast querying.
Also provides the connection for NL-SQL queries.
"""
import csv
import sqlite3
import os
from pathlib import Path
from typing import Optional
from backend.config import SYNTHETIC_DATA_DIR, PROJECT_ROOT

DB_PATH = PROJECT_ROOT / "prajna.db"

_connection: Optional[sqlite3.Connection] = None


def get_connection() -> sqlite3.Connection:
    """Get or create the SQLite connection."""
    global _connection
    if _connection is None:
        _connection = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA journal_mode=WAL")
        _connection.execute("PRAGMA foreign_keys=ON")
    return _connection


def init_db():
    """Create tables and load CSV data into SQLite."""
    conn = get_connection()
    cur = conn.cursor()

    # ─── Schema ───
    cur.executescript("""
        DROP TABLE IF EXISTS ChargesheetDetails;
        DROP TABLE IF EXISTS ArrestSurrender;
        DROP TABLE IF EXISTS ActSectionAssociation;
        DROP TABLE IF EXISTS Accused;
        DROP TABLE IF EXISTS Victim;
        DROP TABLE IF EXISTS ComplainantDetails;
        DROP TABLE IF EXISTS CaseMaster;
        DROP TABLE IF EXISTS Employee;
        DROP TABLE IF EXISTS Court;
        DROP TABLE IF EXISTS Unit;
        DROP TABLE IF EXISTS UnitType;
        DROP TABLE IF EXISTS District;
        DROP TABLE IF EXISTS State;
        DROP TABLE IF EXISTS Rank;
        DROP TABLE IF EXISTS Designation;
        DROP TABLE IF EXISTS CaseCategory;
        DROP TABLE IF EXISTS GravityOffence;
        DROP TABLE IF EXISTS CaseStatusMaster;
        DROP TABLE IF EXISTS CrimeHead;
        DROP TABLE IF EXISTS CrimeSubHead;
        DROP TABLE IF EXISTS Act;
        DROP TABLE IF EXISTS Section;
        DROP TABLE IF EXISTS ReligionMaster;
        DROP TABLE IF EXISTS CasteMaster;
        DROP TABLE IF EXISTS OccupationMaster;

        CREATE TABLE State (
            StateID INTEGER PRIMARY KEY,
            StateName TEXT,
            NationalityID INTEGER,
            Active INTEGER
        );

        CREATE TABLE District (
            DistrictID INTEGER PRIMARY KEY,
            DistrictName TEXT,
            StateID INTEGER,
            Active INTEGER
        );

        CREATE TABLE UnitType (
            UnitTypeID INTEGER PRIMARY KEY,
            UnitTypeName TEXT,
            CityDistState TEXT,
            Hierarchy INTEGER,
            Active INTEGER
        );

        CREATE TABLE Unit (
            UnitID INTEGER PRIMARY KEY,
            UnitName TEXT,
            TypeID INTEGER,
            ParentUnit INTEGER,
            NationalityID INTEGER,
            StateID INTEGER,
            DistrictID INTEGER,
            Active INTEGER
        );

        CREATE TABLE Rank (
            RankID INTEGER PRIMARY KEY,
            RankName TEXT,
            Hierarchy INTEGER,
            Active INTEGER
        );

        CREATE TABLE Designation (
            DesignationID INTEGER PRIMARY KEY,
            DesignationName TEXT,
            Active INTEGER,
            SortOrder INTEGER
        );

        CREATE TABLE Employee (
            EmployeeID INTEGER PRIMARY KEY,
            DistrictID INTEGER,
            UnitID INTEGER,
            RankID INTEGER,
            DesignationID INTEGER,
            KGID TEXT,
            FirstName TEXT,
            EmployeeDOB TEXT,
            GenderID INTEGER,
            BloodGroupID INTEGER,
            PhysicallyChallenged INTEGER,
            AppointmentDate TEXT
        );

        CREATE TABLE Court (
            CourtID INTEGER PRIMARY KEY,
            CourtName TEXT,
            DistrictID INTEGER,
            StateID INTEGER,
            Active INTEGER
        );

        CREATE TABLE CaseCategory (
            CaseCategoryID INTEGER PRIMARY KEY,
            LookupValue TEXT
        );

        CREATE TABLE GravityOffence (
            GravityOffenceID INTEGER PRIMARY KEY,
            LookupValue TEXT
        );

        CREATE TABLE CaseStatusMaster (
            CaseStatusID INTEGER PRIMARY KEY,
            CaseStatusName TEXT
        );

        CREATE TABLE CrimeHead (
            CrimeHeadID INTEGER PRIMARY KEY,
            CrimeGroupName TEXT,
            Active INTEGER
        );

        CREATE TABLE CrimeSubHead (
            CrimeSubHeadID INTEGER PRIMARY KEY,
            CrimeHeadID INTEGER,
            CrimeHeadName TEXT,
            SeqID INTEGER
        );

        CREATE TABLE Act (
            ActCode TEXT PRIMARY KEY,
            ActDescription TEXT,
            ShortName TEXT,
            Active INTEGER
        );

        CREATE TABLE Section (
            ActCode TEXT,
            SectionCode TEXT,
            SectionDescription TEXT,
            Active INTEGER,
            PRIMARY KEY (ActCode, SectionCode)
        );

        CREATE TABLE ReligionMaster (
            ReligionID INTEGER PRIMARY KEY,
            ReligionName TEXT
        );

        CREATE TABLE CasteMaster (
            caste_master_id INTEGER PRIMARY KEY,
            caste_master_name TEXT
        );

        CREATE TABLE OccupationMaster (
            OccupationID INTEGER PRIMARY KEY,
            OccupationName TEXT
        );

        CREATE TABLE CaseMaster (
            CaseMasterID INTEGER PRIMARY KEY,
            CrimeNo TEXT,
            CaseNo TEXT,
            CrimeRegisteredDate TEXT,
            PolicePersonID INTEGER,
            PoliceStationID INTEGER,
            CaseCategoryID INTEGER,
            GravityOffenceID INTEGER,
            CrimeMajorHeadID INTEGER,
            CrimeMinorHeadID INTEGER,
            CaseStatusID INTEGER,
            CourtID INTEGER,
            IncidentFromDate TEXT,
            IncidentToDate TEXT,
            InfoReceivedPSDate TEXT,
            latitude REAL,
            longitude REAL,
            BriefFacts TEXT
        );

        CREATE TABLE ComplainantDetails (
            ComplainantID INTEGER PRIMARY KEY,
            CaseMasterID INTEGER,
            ComplainantName TEXT,
            AgeYear INTEGER,
            OccupationID INTEGER,
            ReligionID INTEGER,
            CasteID INTEGER,
            GenderID INTEGER
        );

        CREATE TABLE Victim (
            VictimMasterID INTEGER PRIMARY KEY,
            CaseMasterID INTEGER,
            VictimName TEXT,
            AgeYear INTEGER,
            GenderID TEXT,
            VictimPolice INTEGER
        );

        CREATE TABLE Accused (
            AccusedMasterID INTEGER PRIMARY KEY,
            CaseMasterID INTEGER,
            AccusedName TEXT,
            AgeYear INTEGER,
            GenderID TEXT,
            PersonID TEXT
        );

        CREATE TABLE ActSectionAssociation (
            CaseMasterID INTEGER,
            ActID TEXT,
            SectionID TEXT,
            ActOrderID INTEGER,
            SectionOrderID INTEGER
        );

        CREATE TABLE ArrestSurrender (
            ArrestSurrenderID INTEGER PRIMARY KEY,
            CaseMasterID INTEGER,
            ArrestSurrenderTypeID INTEGER,
            ArrestSurrenderDate TEXT,
            ArrestSurrenderStateId INTEGER,
            ArrestSurrenderDistrictId INTEGER,
            PoliceStationID INTEGER,
            IOID INTEGER,
            CourtID INTEGER,
            AccusedMasterID INTEGER,
            IsAccused INTEGER,
            IsComplainantAccused INTEGER
        );

        CREATE TABLE ChargesheetDetails (
            CSID INTEGER PRIMARY KEY,
            CaseMasterID INTEGER,
            csdate TEXT,
            cstype TEXT,
            PolicePersonID INTEGER
        );

        -- Indexes for fast queries
        CREATE INDEX idx_case_station ON CaseMaster(PoliceStationID);
        CREATE INDEX idx_case_crime_head ON CaseMaster(CrimeMajorHeadID);
        CREATE INDEX idx_case_sub_head ON CaseMaster(CrimeMinorHeadID);
        CREATE INDEX idx_case_status ON CaseMaster(CaseStatusID);
        CREATE INDEX idx_case_date ON CaseMaster(CrimeRegisteredDate);
        CREATE INDEX idx_case_district ON CaseMaster(PoliceStationID);
        CREATE INDEX idx_accused_case ON Accused(CaseMasterID);
        CREATE INDEX idx_victim_case ON Victim(CaseMasterID);
        CREATE INDEX idx_complainant_case ON ComplainantDetails(CaseMasterID);
        CREATE INDEX idx_arrest_case ON ArrestSurrender(CaseMasterID);
        CREATE INDEX idx_arrest_accused ON ArrestSurrender(AccusedMasterID);
        CREATE INDEX idx_act_section_case ON ActSectionAssociation(CaseMasterID);
        CREATE INDEX idx_chargesheet_case ON ChargesheetDetails(CaseMasterID);
        CREATE INDEX idx_unit_district ON Unit(DistrictID);
        CREATE INDEX idx_employee_unit ON Employee(UnitID);

        -- Full-text search on BriefFacts (MO text)
        CREATE VIRTUAL TABLE IF NOT EXISTS CaseMaster_fts USING fts5(
            CaseMasterID, BriefFacts, CrimeNo
        );
    """)
    conn.commit()

    # ─── Load CSVs ───
    csv_table_map = {
        "State": "State",
        "District": "District",
        "UnitType": "UnitType",
        "Unit": "Unit",
        "Rank": "Rank",
        "Designation": "Designation",
        "Employee": "Employee",
        "Court": "Court",
        "CaseCategory": "CaseCategory",
        "GravityOffence": "GravityOffence",
        "CaseStatusMaster": "CaseStatusMaster",
        "CrimeHead": "CrimeHead",
        "CrimeSubHead": "CrimeSubHead",
        "Act": "Act",
        "Section": "Section",
        "ReligionMaster": "ReligionMaster",
        "CasteMaster": "CasteMaster",
        "OccupationMaster": "OccupationMaster",
        "CaseMaster": "CaseMaster",
        "ComplainantDetails": "ComplainantDetails",
        "Victim": "Victim",
        "Accused": "Accused",
        "ActSectionAssociation": "ActSectionAssociation",
        "ArrestSurrender": "ArrestSurrender",
        "ChargesheetDetails": "ChargesheetDetails",
    }

    for csv_name, table_name in csv_table_map.items():
        csv_path = SYNTHETIC_DATA_DIR / f"{csv_name}.csv"
        if not csv_path.exists():
            print(f"  [!] {csv_name}.csv not found, skipping")
            continue

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            placeholders = ",".join(["?"] * len(header))
            insert_sql = f"INSERT INTO {table_name} VALUES ({placeholders})"

            rows = []
            for row in reader:
                # Handle empty strings as None
                processed = [None if v == "" else v for v in row]
                rows.append(processed)

            try:
                cur.executemany(insert_sql, rows)
                print(f"  [OK] {table_name}: {len(rows)} rows loaded")
            except Exception as e:
                print(f"  [ERR] {table_name}: {e}")

    # Populate FTS index
    cur.execute("""
        INSERT INTO CaseMaster_fts (CaseMasterID, BriefFacts, CrimeNo)
        SELECT CaseMasterID, BriefFacts, CrimeNo FROM CaseMaster
    """)

    conn.commit()
    print(f"\n  [OK] Database initialized at {DB_PATH}")
    return conn


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Execute a SELECT query and return results as list of dicts."""
    conn = get_connection()
    cur = conn.execute(sql, params)
    columns = [desc[0] for desc in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def execute(sql: str, params: tuple = ()) -> int:
    """Execute an INSERT/UPDATE/DELETE and return affected rows."""
    conn = get_connection()
    cur = conn.execute(sql, params)
    conn.commit()
    return cur.rowcount


def get_schema_description() -> str:
    """Return a string describing all tables and their columns.
    Used by the NL→SQL engine to understand the schema."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%' ORDER BY name")
    tables = [row[0] for row in cur.fetchall()]

    schema_parts = []
    for table in tables:
        cur.execute(f"PRAGMA table_info({table})")
        cols = cur.fetchall()
        col_descs = [f"  {c[1]} {c[2]}" for c in cols]
        schema_parts.append(f"TABLE {table}:\n" + "\n".join(col_descs))

    # Add reference data for context
    schema_parts.append("\n-- Reference values:")
    for ref_table, col in [
        ("CrimeHead", "CrimeGroupName"),
        ("CrimeSubHead", "CrimeHeadName"),
        ("CaseStatusMaster", "CaseStatusName"),
        ("District", "DistrictName"),
        ("CaseCategory", "LookupValue"),
        ("GravityOffence", "LookupValue"),
    ]:
        try:
            cur.execute(f"SELECT * FROM {ref_table}")
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description]
            vals = [dict(zip(cols, r)) for r in rows]
            schema_parts.append(f"-- {ref_table}: {vals}")
        except Exception:
            pass

    return "\n\n".join(schema_parts)


# Initialize on first import if data exists
if SYNTHETIC_DATA_DIR.exists() and not DB_PATH.exists():
    print("Initializing PRAJNA database from synthetic data...")
    init_db()
