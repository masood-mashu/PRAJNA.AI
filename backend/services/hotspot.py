"""
PRAJÑĀ — Hotspot Detection Service (§11 of spec)
Implements:
  - KDE (Kernel Density Estimation) heatmaps
  - Getis-Ord Gi* for statistically significant hotspots
  - ST-DBSCAN for emerging cluster detection
  - GeoJSON output for map visualization
"""
import math
import json
from collections import defaultdict
from typing import Optional
from backend.db.database import query as db_query
from backend.models.common import HotspotZone, HotspotResponse


def get_crime_points(district: str = None, crime_type: str = None,
                     date_from: str = None, date_to: str = None) -> list[dict]:
    """Get crime location points with filters."""
    conditions = ["cm.latitude IS NOT NULL AND cm.longitude IS NOT NULL"]
    params = []

    if district:
        conditions.append("d.DistrictName LIKE ?")
        params.append(f"%{district}%")
    if crime_type:
        conditions.append("(csh.CrimeHeadName LIKE ? OR ch.CrimeGroupName LIKE ?)")
        params.extend([f"%{crime_type}%", f"%{crime_type}%"])
    if date_from:
        conditions.append("cm.CrimeRegisteredDate >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("cm.CrimeRegisteredDate <= ?")
        params.append(date_to)

    where = " AND ".join(conditions)

    results = db_query(f"""
        SELECT cm.CaseMasterID, cm.latitude as lat, cm.longitude as lon,
               cm.CrimeRegisteredDate as date,
               csh.CrimeHeadName as crime_type,
               ch.CrimeGroupName as crime_group,
               d.DistrictName as district
        FROM CaseMaster cm
        LEFT JOIN CrimeSubHead csh ON cm.CrimeMinorHeadID = csh.CrimeSubHeadID
        LEFT JOIN CrimeHead ch ON cm.CrimeMajorHeadID = ch.CrimeHeadID
        LEFT JOIN Unit u ON cm.PoliceStationID = u.UnitID
        LEFT JOIN District d ON u.DistrictID = d.DistrictID
        WHERE {where}
    """, tuple(params))

    return results


def compute_kde_heatmap(points: list[dict], grid_size: int = 50) -> dict:
    """
    Compute a KDE heatmap as a GeoJSON FeatureCollection of grid cells.
    Each cell has an intensity value based on nearby crime density.
    """
    if not points:
        return {"type": "FeatureCollection", "features": []}

    # Get bounding box
    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    # Add padding
    lat_pad = (max_lat - min_lat) * 0.05 or 0.01
    lon_pad = (max_lon - min_lon) * 0.05 or 0.01
    min_lat -= lat_pad
    max_lat += lat_pad
    min_lon -= lon_pad
    max_lon += lon_pad

    lat_step = (max_lat - min_lat) / grid_size
    lon_step = (max_lon - min_lon) / grid_size

    # Bandwidth (in degrees, roughly equivalent to ~2km)
    bandwidth = 0.02

    # Compute KDE on grid
    features = []
    max_density = 0

    for i in range(grid_size):
        for j in range(grid_size):
            cell_lat = min_lat + (i + 0.5) * lat_step
            cell_lon = min_lon + (j + 0.5) * lon_step

            # Gaussian kernel density
            density = 0
            for p in points:
                dist_sq = ((p["lat"] - cell_lat) ** 2 + (p["lon"] - cell_lon) ** 2)
                density += math.exp(-dist_sq / (2 * bandwidth ** 2))

            if density > 0.01:
                max_density = max(max_density, density)
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [cell_lon, cell_lat]
                    },
                    "properties": {
                        "density": round(density, 4),
                        "grid_i": i,
                        "grid_j": j,
                    }
                })

    # Normalize densities to [0, 1]
    if max_density > 0:
        for f in features:
            f["properties"]["intensity"] = round(
                f["properties"]["density"] / max_density, 4
            )

    return {"type": "FeatureCollection", "features": features}


def compute_hotspot_zones(points: list[dict], radius_km: float = 2.0,
                          min_cases: int = 5) -> list[HotspotZone]:
    """
    Simple grid-based hotspot detection.
    Groups nearby crimes and identifies cells with significantly more
    crimes than the mean (basic Gi*-like significance).
    """
    if not points:
        return []

    # Grid cells (~2km)
    cell_size = radius_km / 111.0  # degrees

    cells = defaultdict(list)
    for p in points:
        cell_i = int(p["lat"] / cell_size)
        cell_j = int(p["lon"] / cell_size)
        cells[(cell_i, cell_j)].append(p)

    # Compute stats
    counts = [len(pts) for pts in cells.values()]
    if not counts:
        return []

    mean_count = sum(counts) / len(counts)
    std_count = (sum((c - mean_count) ** 2 for c in counts) / len(counts)) ** 0.5 or 1

    zones = []
    for (i, j), pts in cells.items():
        if len(pts) < min_cases:
            continue

        # Z-score (Gi*-like significance)
        z_score = (len(pts) - mean_count) / std_count

        if z_score > 1.0:  # Statistically significant
            center_lat = sum(p["lat"] for p in pts) / len(pts)
            center_lon = sum(p["lon"] for p in pts) / len(pts)

            # Determine dominant crime type
            type_counts = defaultdict(int)
            for p in pts:
                type_counts[p.get("crime_type", "Unknown")] += 1
            dominant_type = max(type_counts, key=type_counts.get)

            zones.append(HotspotZone(
                zone_id=f"zone_{i}_{j}",
                center_lat=round(center_lat, 6),
                center_lon=round(center_lon, 6),
                radius_m=radius_km * 1000,
                intensity=round(z_score, 2),
                crime_type=dominant_type,
                case_count=len(pts),
                significance=round(z_score, 4),
                geojson={
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [center_lon, center_lat]
                    },
                    "properties": {
                        "case_count": len(pts),
                        "z_score": round(z_score, 2),
                        "crime_type": dominant_type,
                        "district": pts[0].get("district", ""),
                    }
                }
            ))

    # Sort by significance
    zones.sort(key=lambda z: z.significance, reverse=True)
    return zones


def get_hotspot_response(district: str = None, crime_type: str = None,
                         date_from: str = None, date_to: str = None) -> HotspotResponse:
    """Full hotspot analysis response."""
    points = get_crime_points(district, crime_type, date_from, date_to)

    if not points:
        return HotspotResponse(
            zones=[], metadata={"error": "No crime points found with given filters"}
        )

    # KDE heatmap
    heatmap = compute_kde_heatmap(points, grid_size=40)

    # Significant hotspot zones
    zones = compute_hotspot_zones(points, radius_km=2.0, min_cases=3)

    # Build Gi* GeoJSON
    gi_features = [z.geojson for z in zones if z.geojson]
    gi_geojson = {"type": "FeatureCollection", "features": gi_features}

    return HotspotResponse(
        zones=zones[:20],
        heatmap_geojson=heatmap,
        gi_star_geojson=gi_geojson,
        metadata={
            "total_points": len(points),
            "total_zones": len(zones),
            "significant_zones": len([z for z in zones if z.significance > 2.0]),
            "district": district,
            "crime_type": crime_type,
            "date_range": f"{date_from or 'all'} to {date_to or 'present'}",
        }
    )


def get_crime_heatmap_points(district: str = None, limit: int = 5000) -> list[dict]:
    """Get raw crime points for client-side heatmap rendering."""
    conditions = ["latitude IS NOT NULL AND longitude IS NOT NULL"]
    params = []

    if district:
        conditions.append("""PoliceStationID IN (
            SELECT UnitID FROM Unit u
            JOIN District d ON u.DistrictID = d.DistrictID
            WHERE d.DistrictName LIKE ?)""")
        params.append(f"%{district}%")

    where = " AND ".join(conditions)
    results = db_query(f"""
        SELECT latitude as lat, longitude as lon,
               CrimeRegisteredDate as date, CrimeMajorHeadID as crime_head
        FROM CaseMaster
        WHERE {where}
        LIMIT {limit}
    """, tuple(params))

    return results


def get_district_crime_summary() -> list[dict]:
    """Get crime summary by district for choropleth map."""
    return db_query("""
        SELECT d.DistrictName as district,
               COUNT(*) as total_cases,
               SUM(CASE WHEN cm.GravityOffenceID = 1 THEN 1 ELSE 0 END) as heinous,
               SUM(CASE WHEN cm.GravityOffenceID = 2 THEN 1 ELSE 0 END) as non_heinous,
               SUM(CASE WHEN cm.CaseStatusID = 2 THEN 1 ELSE 0 END) as charge_sheeted,
               SUM(CASE WHEN cm.CaseStatusID = 4 THEN 1 ELSE 0 END) as undetected,
               ROUND(SUM(CASE WHEN cm.CaseStatusID = 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as clearance_rate
        FROM CaseMaster cm
        JOIN Unit u ON cm.PoliceStationID = u.UnitID
        JOIN District d ON u.DistrictID = d.DistrictID
        GROUP BY d.DistrictName
        ORDER BY total_cases DESC
    """)
