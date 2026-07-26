"""
PRAJÑĀ — FastAPI Main Application
Crime Intelligence Operating System for Karnataka State Police

API endpoints per spec §C:
  POST /v1/ask              — Main NL query
  GET  /v1/entity/{id}      — Entity lookup
  GET  /v1/entity/{id}/links — Subgraph expansion
  POST /v1/graph/path       — Shortest evidence path
  POST /v1/graph/community  — Community detection
  POST /v1/graph/networks   — Criminal network detection
  GET  /v1/graph/stats      — Graph statistics
  POST /v1/graph/centrality — Centrality analysis
  POST /v1/pattern/similar  — Crime DNA search
  GET  /v1/geo/hotspots     — Hotspot analysis
  GET  /v1/geo/heatmap      — Raw heatmap points
  GET  /v1/geo/districts    — District crime summary
  GET  /v1/cases            — Case listing
  GET  /v1/cases/{id}       — Case detail
  GET  /v1/stats/overview   — Dashboard statistics
"""
import sys
import os
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from typing import Optional
import json

# ─── Initialize database ───
from backend.db.database import init_db, query as db_query, get_connection, DB_PATH
from backend.config import SYNTHETIC_DATA_DIR

# Check if DB needs initialization
if not DB_PATH.exists() and SYNTHETIC_DATA_DIR.exists():
    print("Initializing database...")
    init_db()

# ─── Import services ───
from backend.db.graph_db import (
    build_graph, get_entity_subgraph, find_shortest_path,
    find_case_connections, search_entities, get_graph
)
from backend.services.nl_engine import process_query
from backend.services.graph_analytics import (
    detect_communities, analyze_centrality,
    find_criminal_networks, get_graph_stats
)
from backend.services.hotspot import (
    get_hotspot_response, get_crime_heatmap_points,
    get_district_crime_summary
)
from backend.models.common import AskRequest, AskResponse

# ─── App ───
app = FastAPI(
    title="PRAJNA - Crime Intelligence OS",
    description="Karnataka State Police Crime Intelligence Operating System",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    """Initialize services on startup."""
    print("\n=== PRAJNA - Starting Crime Intelligence OS ===")

    # Ensure DB is ready
    if not DB_PATH.exists():
        if SYNTHETIC_DATA_DIR.exists():
            init_db()
        else:
            print("[!] No data found. Run generate_data.py first.")
            return

    # Build knowledge graph
    print("Building knowledge graph...")
    build_graph()
    print("[OK] PRAJNA ready.\n")


# ═══════════════════════════════════════════
# NL Query Endpoint
# ═══════════════════════════════════════════

@app.post("/v1/ask", response_model=AskResponse)
async def ask(request: AskRequest):
    """
    Main natural language query endpoint.
    Accepts Kannada, English, or mixed-language queries.
    Routes to SQL, Graph, Vector, or Hybrid processing.
    """
    if not request.query.strip():
        raise HTTPException(400, "Query cannot be empty")

    result = process_query(request)
    return result


# ═══════════════════════════════════════════
# Entity Endpoints
# ═══════════════════════════════════════════

@app.get("/v1/entity/{entity_id}")
async def get_entity(entity_id: str):
    """Get entity details with provenance."""
    G = get_graph()
    if entity_id not in G:
        raise HTTPException(404, f"Entity {entity_id} not found")

    data = dict(G.nodes[entity_id])
    neighbors = list(G.neighbors(entity_id))

    return {
        "id": entity_id,
        "properties": data,
        "connections": len(neighbors),
        "neighbor_types": {},
    }


@app.get("/v1/entity/{entity_id}/links")
async def get_entity_links(
    entity_id: str,
    hops: int = Query(default=2, ge=1, le=5),
    max_nodes: int = Query(default=100, ge=10, le=500),
):
    """Get the subgraph around an entity."""
    subgraph = get_entity_subgraph(entity_id, hops=hops, max_nodes=max_nodes)
    return subgraph.model_dump()


@app.get("/v1/entity/search/{name}")
async def search_entity(name: str, entity_type: Optional[str] = None):
    """Search entities by name."""
    results = search_entities(name, entity_type)
    return {"results": [r.model_dump() for r in results], "count": len(results)}


# ═══════════════════════════════════════════
# Graph Analytics Endpoints
# ═══════════════════════════════════════════

@app.post("/v1/graph/path")
async def graph_path(source: str, target: str, max_hops: int = 6):
    """Find shortest evidence path between two entities."""
    result = find_shortest_path(source, target, max_hops)
    return result.model_dump()


@app.post("/v1/graph/community")
async def graph_community(seed_ids: list[str] = None, min_size: int = 3):
    """Detect communities, optionally around seed nodes."""
    results = detect_communities(seed_ids, min_size)
    return {"communities": [r.model_dump() for r in results], "count": len(results)}


@app.post("/v1/graph/centrality")
async def graph_centrality(node_ids: list[str] = None, top_n: int = 20):
    """Compute centrality metrics for influence ranking."""
    results = analyze_centrality(node_ids, top_n)
    return {"results": [r.model_dump() for r in results], "count": len(results)}


@app.get("/v1/graph/networks")
async def graph_networks(min_members: int = 2):
    """Detect criminal networks."""
    results = find_criminal_networks(min_members=min_members)
    return {"networks": results, "count": len(results)}


@app.get("/v1/graph/stats")
async def graph_stats():
    """Get knowledge graph statistics."""
    return get_graph_stats()


# ═══════════════════════════════════════════
# Geospatial Endpoints
# ═══════════════════════════════════════════

@app.get("/v1/geo/hotspots")
async def geo_hotspots(
    district: Optional[str] = None,
    crime_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    """Get hotspot analysis (KDE + Gi* zones)."""
    result = get_hotspot_response(district, crime_type, date_from, date_to)
    return result.model_dump()


@app.get("/v1/geo/heatmap")
async def geo_heatmap(
    district: Optional[str] = None,
    limit: int = Query(default=5000, ge=100, le=10000),
):
    """Get raw crime points for client-side heatmap."""
    points = get_crime_heatmap_points(district, limit)
    return {"points": points, "count": len(points)}


@app.get("/v1/geo/districts")
async def geo_districts():
    """Get district-level crime summary for choropleth."""
    return get_district_crime_summary()


# ═══════════════════════════════════════════
# Case Endpoints
# ═══════════════════════════════════════════

@app.get("/v1/cases")
async def list_cases(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    district: Optional[str] = None,
    crime_type: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
):
    """List cases with filters and pagination."""
    conditions = ["1=1"]
    params = []

    if district:
        conditions.append("d.DistrictName LIKE ?")
        params.append(f"%{district}%")
    if crime_type:
        conditions.append("csh.CrimeHeadName LIKE ?")
        params.append(f"%{crime_type}%")
    if status:
        conditions.append("csm.CaseStatusName LIKE ?")
        params.append(f"%{status}%")
    if date_from:
        conditions.append("cm.CrimeRegisteredDate >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("cm.CrimeRegisteredDate <= ?")
        params.append(date_to)
    if search:
        conditions.append("cm.BriefFacts LIKE ?")
        params.append(f"%{search}%")

    where = " AND ".join(conditions)
    offset = (page - 1) * per_page

    # Count
    count_result = db_query(f"""
        SELECT COUNT(*) as total FROM CaseMaster cm
        LEFT JOIN CrimeSubHead csh ON cm.CrimeMinorHeadID = csh.CrimeSubHeadID
        LEFT JOIN CaseStatusMaster csm ON cm.CaseStatusID = csm.CaseStatusID
        LEFT JOIN Unit u ON cm.PoliceStationID = u.UnitID
        LEFT JOIN District d ON u.DistrictID = d.DistrictID
        WHERE {where}
    """, tuple(params))
    total = count_result[0]["total"] if count_result else 0

    # Data
    cases = db_query(f"""
        SELECT cm.CaseMasterID, cm.CrimeNo, cm.CaseNo, cm.CrimeRegisteredDate,
               cm.latitude, cm.longitude, cm.BriefFacts,
               csh.CrimeHeadName as crime_type,
               ch.CrimeGroupName as crime_group,
               csm.CaseStatusName as status,
               u.UnitName as station,
               d.DistrictName as district,
               go.LookupValue as gravity
        FROM CaseMaster cm
        LEFT JOIN CrimeSubHead csh ON cm.CrimeMinorHeadID = csh.CrimeSubHeadID
        LEFT JOIN CrimeHead ch ON cm.CrimeMajorHeadID = ch.CrimeHeadID
        LEFT JOIN CaseStatusMaster csm ON cm.CaseStatusID = csm.CaseStatusID
        LEFT JOIN Unit u ON cm.PoliceStationID = u.UnitID
        LEFT JOIN District d ON u.DistrictID = d.DistrictID
        LEFT JOIN GravityOffence go ON cm.GravityOffenceID = go.GravityOffenceID
        WHERE {where}
        ORDER BY cm.CrimeRegisteredDate DESC
        LIMIT {per_page} OFFSET {offset}
    """, tuple(params))

    return {
        "cases": cases,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
    }


@app.get("/v1/cases/{case_id}")
async def get_case(case_id: int):
    """Get full case detail."""
    case = db_query("""
        SELECT cm.*, csh.CrimeHeadName, ch.CrimeGroupName,
               csm.CaseStatusName, u.UnitName, d.DistrictName,
               go.LookupValue as gravity
        FROM CaseMaster cm
        LEFT JOIN CrimeSubHead csh ON cm.CrimeMinorHeadID = csh.CrimeSubHeadID
        LEFT JOIN CrimeHead ch ON cm.CrimeMajorHeadID = ch.CrimeHeadID
        LEFT JOIN CaseStatusMaster csm ON cm.CaseStatusID = csm.CaseStatusID
        LEFT JOIN Unit u ON cm.PoliceStationID = u.UnitID
        LEFT JOIN District d ON u.DistrictID = d.DistrictID
        LEFT JOIN GravityOffence go ON cm.GravityOffenceID = go.GravityOffenceID
        WHERE cm.CaseMasterID = ?
    """, (case_id,))

    if not case:
        raise HTTPException(404, f"Case {case_id} not found")

    accused = db_query("SELECT * FROM Accused WHERE CaseMasterID = ?", (case_id,))
    victims = db_query("SELECT * FROM Victim WHERE CaseMasterID = ?", (case_id,))
    complainants = db_query("SELECT * FROM ComplainantDetails WHERE CaseMasterID = ?", (case_id,))
    sections = db_query("""
        SELECT a.ShortName, a.ActDescription, asa.SectionID, s.SectionDescription
        FROM ActSectionAssociation asa
        JOIN Act a ON asa.ActID = a.ActCode
        LEFT JOIN Section s ON asa.ActID = s.ActCode AND asa.SectionID = s.SectionCode
        WHERE asa.CaseMasterID = ?
    """, (case_id,))
    arrests = db_query("SELECT * FROM ArrestSurrender WHERE CaseMasterID = ?", (case_id,))
    chargesheet = db_query("SELECT * FROM ChargesheetDetails WHERE CaseMasterID = ?", (case_id,))

    # Graph connections
    graph = find_case_connections(case_id, max_hops=1)

    return {
        "case": case[0],
        "accused": accused,
        "victims": victims,
        "complainants": complainants,
        "sections": sections,
        "arrests": arrests,
        "chargesheet": chargesheet,
        "graph": graph.model_dump(),
    }


# ═══════════════════════════════════════════
# Dashboard Statistics
# ═══════════════════════════════════════════

@app.get("/v1/stats/overview")
async def stats_overview():
    """Dashboard overview statistics."""
    total_cases = db_query("SELECT COUNT(*) as c FROM CaseMaster")[0]["c"]
    total_accused = db_query("SELECT COUNT(*) as c FROM Accused")[0]["c"]
    total_victims = db_query("SELECT COUNT(*) as c FROM Victim")[0]["c"]
    total_arrests = db_query("SELECT COUNT(*) as c FROM ArrestSurrender")[0]["c"]
    total_stations = db_query("SELECT COUNT(*) as c FROM Unit")[0]["c"]
    total_districts = db_query("SELECT COUNT(*) as c FROM District")[0]["c"]

    status_dist = db_query("""
        SELECT csm.CaseStatusName as status, COUNT(*) as count
        FROM CaseMaster cm
        JOIN CaseStatusMaster csm ON cm.CaseStatusID = csm.CaseStatusID
        GROUP BY csm.CaseStatusName
    """)

    crime_dist = db_query("""
        SELECT ch.CrimeGroupName as crime_group, COUNT(*) as count
        FROM CaseMaster cm
        JOIN CrimeHead ch ON cm.CrimeMajorHeadID = ch.CrimeHeadID
        GROUP BY ch.CrimeGroupName
        ORDER BY count DESC
    """)

    monthly_trend = db_query("""
        SELECT SUBSTR(CrimeRegisteredDate, 1, 7) as month, COUNT(*) as count
        FROM CaseMaster
        GROUP BY month ORDER BY month
    """)

    top_districts = db_query("""
        SELECT d.DistrictName as district, COUNT(*) as count
        FROM CaseMaster cm
        JOIN Unit u ON cm.PoliceStationID = u.UnitID
        JOIN District d ON u.DistrictID = d.DistrictID
        GROUP BY d.DistrictName
        ORDER BY count DESC LIMIT 10
    """)

    gravity_dist = db_query("""
        SELECT go.LookupValue as gravity, COUNT(*) as count
        FROM CaseMaster cm
        JOIN GravityOffence go ON cm.GravityOffenceID = go.GravityOffenceID
        GROUP BY go.LookupValue
    """)

    try:
        graph_stats_data = get_graph_stats()
    except Exception:
        graph_stats_data = {}

    return {
        "total_cases": total_cases,
        "total_accused": total_accused,
        "total_victims": total_victims,
        "total_arrests": total_arrests,
        "total_stations": total_stations,
        "total_districts": total_districts,
        "status_distribution": status_dist,
        "crime_distribution": crime_dist,
        "monthly_trend": monthly_trend,
        "top_districts": top_districts,
        "gravity_distribution": gravity_dist,
        "graph_stats": graph_stats_data,
    }


# ═══════════════════════════════════════════
# Health Check
# ═══════════════════════════════════════════

@app.get("/health")
async def health():
    return {"status": "ok", "service": "PRAJNA Crime Intelligence OS"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
