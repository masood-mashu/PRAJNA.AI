"""
PRAJÑĀ — In-memory Knowledge Graph (NetworkX)
Builds a property graph from the relational data for:
  - Multi-hop traversals
  - Community detection
  - Centrality analysis
  - Shortest path with evidence
  - Link discovery

Uses NetworkX for the hackathon demo (no Neo4j Docker dependency).
Production would use Neo4j with GDS.
"""
import networkx as nx
from collections import defaultdict
from typing import Optional
from backend.db.database import query, get_connection
from backend.models.graph import GraphNode, GraphEdge, SubGraph, PathResult

# Global graph instance
_graph: Optional[nx.Graph] = None
_digraph: Optional[nx.DiGraph] = None


def get_graph() -> nx.Graph:
    """Get or build the undirected knowledge graph."""
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def get_digraph() -> nx.DiGraph:
    """Get directed graph (for PageRank, etc.)."""
    global _digraph
    if _digraph is None:
        _digraph = _graph.to_directed() if _graph else build_graph().to_directed()
    return _digraph


def build_graph() -> nx.Graph:
    """
    Build a knowledge graph from the relational data.

    Node types: Case, Person (Accused/Victim/Complainant), Station, District
    Edge types: ACCUSED_IN, VICTIM_IN, COMPLAINANT_IN, REGISTERED_AT, IN_DISTRICT,
                CO_ACCUSED (inferred), SHARED_STATION (inferred)
    """
    global _graph, _digraph
    G = nx.Graph()

    print("Building knowledge graph from relational data...")

    conn = get_connection()
    cur = conn.cursor()

    # ─── Load Districts ───
    districts = query("SELECT DistrictID, DistrictName FROM District")
    for d in districts:
        node_id = f"district_{d['DistrictID']}"
        G.add_node(node_id, label="District", name=d["DistrictName"],
                   display_name=d["DistrictName"], group="district")

    # ─── Load Stations ───
    stations = query("""
        SELECT u.UnitID, u.UnitName, u.DistrictID, d.DistrictName
        FROM Unit u JOIN District d ON u.DistrictID = d.DistrictID
    """)
    for s in stations:
        node_id = f"station_{s['UnitID']}"
        G.add_node(node_id, label="Station", name=s["UnitName"],
                   district_id=s["DistrictID"], display_name=s["UnitName"],
                   group="station")
        G.add_edge(node_id, f"district_{s['DistrictID']}",
                   relationship="IN_DISTRICT", weight=0.5)

    # ─── Load Cases ───
    cases = query("""
        SELECT cm.CaseMasterID, cm.CrimeNo, cm.CaseNo, cm.CrimeRegisteredDate,
               cm.PoliceStationID, cm.CaseCategoryID, cm.CrimeMajorHeadID,
               cm.CrimeMinorHeadID, cm.CaseStatusID, cm.latitude, cm.longitude,
               cm.BriefFacts,
               csh.CrimeHeadName as crime_type,
               ch.CrimeGroupName as crime_group,
               csm.CaseStatusName as status_name
        FROM CaseMaster cm
        LEFT JOIN CrimeSubHead csh ON cm.CrimeMinorHeadID = csh.CrimeSubHeadID
        LEFT JOIN CrimeHead ch ON cm.CrimeMajorHeadID = ch.CrimeHeadID
        LEFT JOIN CaseStatusMaster csm ON cm.CaseStatusID = csm.CaseStatusID
    """)
    for c in cases:
        node_id = f"case_{c['CaseMasterID']}"
        G.add_node(node_id, label="Case",
                   case_id=c["CaseMasterID"],
                   crime_no=c["CrimeNo"],
                   case_no=c["CaseNo"],
                   date=c["CrimeRegisteredDate"],
                   crime_type=c.get("crime_type", ""),
                   crime_group=c.get("crime_group", ""),
                   status=c.get("status_name", ""),
                   lat=c["latitude"], lon=c["longitude"],
                   brief_facts=c["BriefFacts"],
                   display_name=f"Case {c['CrimeNo']}",
                   group="case")

        # Case → Station
        if c["PoliceStationID"]:
            G.add_edge(node_id, f"station_{c['PoliceStationID']}",
                       relationship="REGISTERED_AT", weight=0.3)

    # ─── Load Accused and build person nodes + edges ───
    accused = query("SELECT AccusedMasterID, CaseMasterID, AccusedName, AgeYear, GenderID FROM Accused")
    person_cases = defaultdict(list)  # name → [case_ids] for co-accused detection

    for a in accused:
        node_id = f"accused_{a['AccusedMasterID']}"
        name = a["AccusedName"] or "Unknown"
        G.add_node(node_id, label="Person", role="accused",
                   name=name, age=a["AgeYear"], gender=a["GenderID"],
                   display_name=name, group="accused")
        G.add_edge(node_id, f"case_{a['CaseMasterID']}",
                   relationship="ACCUSED_IN", weight=1.0)

        # Track for co-accused detection
        person_cases[a["CaseMasterID"]].append(node_id)

    # ─── Co-accused edges (persons accused in the same case) ───
    for case_id, accused_nodes in person_cases.items():
        if len(accused_nodes) > 1:
            for i in range(len(accused_nodes)):
                for j in range(i + 1, len(accused_nodes)):
                    if G.has_edge(accused_nodes[i], accused_nodes[j]):
                        # Strengthen existing co-accused edge
                        G[accused_nodes[i]][accused_nodes[j]]["weight"] += 1.0
                        G[accused_nodes[i]][accused_nodes[j]]["shared_cases"].append(case_id)
                    else:
                        G.add_edge(accused_nodes[i], accused_nodes[j],
                                   relationship="CO_ACCUSED",
                                   weight=1.0,
                                   shared_cases=[case_id])

    # ─── Load Victims ───
    victims = query("SELECT VictimMasterID, CaseMasterID, VictimName, AgeYear, GenderID FROM Victim")
    for v in victims:
        node_id = f"victim_{v['VictimMasterID']}"
        name = v["VictimName"] or "Unknown"
        G.add_node(node_id, label="Person", role="victim",
                   name=name, age=v["AgeYear"], gender=v["GenderID"],
                   display_name=name, group="victim")
        G.add_edge(node_id, f"case_{v['CaseMasterID']}",
                   relationship="VICTIM_IN", weight=0.8)

    # ─── Load Complainants ───
    complainants = query("SELECT ComplainantID, CaseMasterID, ComplainantName, AgeYear FROM ComplainantDetails")
    for comp in complainants:
        node_id = f"complainant_{comp['ComplainantID']}"
        name = comp["ComplainantName"] or "Unknown"
        G.add_node(node_id, label="Person", role="complainant",
                   name=name, age=comp["AgeYear"],
                   display_name=name, group="complainant")
        G.add_edge(node_id, f"case_{comp['CaseMasterID']}",
                   relationship="COMPLAINANT_IN", weight=0.5)

    # ─── Infer: Accused with multiple cases (repeat offenders) ───
    # Find accused names that appear in multiple cases
    repeat_offenders = query("""
        SELECT AccusedName, GROUP_CONCAT(CaseMasterID) as cases, COUNT(*) as case_count
        FROM Accused
        WHERE AccusedName IS NOT NULL AND AccusedName != ''
        GROUP BY AccusedName
        HAVING COUNT(*) > 1
    """)
    for ro in repeat_offenders:
        case_ids = ro["cases"].split(",")
        accused_in_cases = query(
            f"SELECT AccusedMasterID, CaseMasterID FROM Accused WHERE AccusedName = ?",
            (ro["AccusedName"],)
        )
        nodes = [f"accused_{a['AccusedMasterID']}" for a in accused_in_cases]
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                if not G.has_edge(nodes[i], nodes[j]):
                    G.add_edge(nodes[i], nodes[j],
                               relationship="SAME_PERSON",
                               weight=2.0,
                               match_type="name_match")

    _graph = G
    _digraph = G.to_directed()

    print(f"  [OK] Knowledge graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print(f"    Node types: {dict(count_node_types(G))}")
    print(f"    Edge types: {dict(count_edge_types(G))}")

    return G


def count_node_types(G: nx.Graph) -> dict:
    """Count nodes by label."""
    counts = defaultdict(int)
    for _, data in G.nodes(data=True):
        counts[data.get("label", "unknown")] += 1
    return dict(counts)


def count_edge_types(G: nx.Graph) -> dict:
    """Count edges by relationship type."""
    counts = defaultdict(int)
    for _, _, data in G.edges(data=True):
        counts[data.get("relationship", "unknown")] += 1
    return dict(counts)


# ─── Graph Query Functions ───

def get_entity_subgraph(entity_id: str, hops: int = 2, max_nodes: int = 100) -> SubGraph:
    """Get the subgraph around an entity up to N hops."""
    G = get_graph()

    if entity_id not in G:
        return SubGraph(nodes=[], edges=[], metadata={"error": f"Entity {entity_id} not found"})

    # BFS to get neighbors up to N hops
    visited = {entity_id}
    frontier = {entity_id}
    for _ in range(hops):
        next_frontier = set()
        for node in frontier:
            for neighbor in G.neighbors(node):
                if neighbor not in visited and len(visited) < max_nodes:
                    visited.add(neighbor)
                    next_frontier.add(neighbor)
        frontier = next_frontier

    # Build subgraph
    nodes = []
    for nid in visited:
        data = G.nodes[nid]
        nodes.append(GraphNode(
            id=nid,
            label=data.get("label", ""),
            properties={k: v for k, v in data.items() if k not in ("label", "display_name", "group")},
            display_name=data.get("display_name", nid),
            group=data.get("group", ""),
        ))

    edges = []
    for u, v, data in G.edges(data=True):
        if u in visited and v in visited:
            props = {k: v_val for k, v_val in data.items() if k not in ("relationship", "weight")}
            # Serialize lists for JSON
            for k, v_val in props.items():
                if isinstance(v_val, list):
                    props[k] = str(v_val)
            edges.append(GraphEdge(
                source=u, target=v,
                relationship=data.get("relationship", ""),
                weight=data.get("weight", 1.0),
                properties=props,
            ))

    return SubGraph(
        nodes=nodes, edges=edges,
        metadata={"center": entity_id, "hops": hops, "total_nodes": len(nodes)}
    )


def find_shortest_path(source: str, target: str, max_hops: int = 6) -> PathResult:
    """Find shortest path between two entities with evidence."""
    G = get_graph()

    if source not in G or target not in G:
        return PathResult(path=[], edges=[], total_hops=0, confidence=0.0,
                          evidence=[f"Entity not found: {source if source not in G else target}"])

    try:
        path_nodes = nx.shortest_path(G, source, target)
    except nx.NetworkXNoPath:
        return PathResult(path=[], edges=[], total_hops=0, confidence=0.0,
                          evidence=["No path found between the entities"])

    if len(path_nodes) - 1 > max_hops:
        return PathResult(path=[], edges=[], total_hops=len(path_nodes) - 1,
                          confidence=0.0,
                          evidence=[f"Path too long ({len(path_nodes)-1} hops > max {max_hops})"])

    # Build result
    nodes = []
    evidence = []
    for nid in path_nodes:
        data = G.nodes[nid]
        nodes.append(GraphNode(
            id=nid, label=data.get("label", ""),
            properties={k: v for k, v in data.items() if k not in ("label", "display_name", "group")},
            display_name=data.get("display_name", nid),
            group=data.get("group", ""),
        ))
        if data.get("label") == "Case":
            evidence.append(data.get("crime_no", nid))

    edges = []
    for i in range(len(path_nodes) - 1):
        edge_data = G.edges[path_nodes[i], path_nodes[i+1]]
        edges.append(GraphEdge(
            source=path_nodes[i], target=path_nodes[i+1],
            relationship=edge_data.get("relationship", ""),
            weight=edge_data.get("weight", 1.0),
        ))

    # Confidence based on path length (shorter = more confident)
    confidence = max(0.3, 1.0 - (len(path_nodes) - 2) * 0.15)

    return PathResult(
        path=nodes, edges=edges,
        total_hops=len(path_nodes) - 1,
        confidence=round(confidence, 2),
        evidence=evidence,
    )


def find_case_connections(case_id: int, max_hops: int = 3) -> SubGraph:
    """Find all entities connected to a case within N hops."""
    return get_entity_subgraph(f"case_{case_id}", hops=max_hops)


def find_accused_network(accused_id: int, hops: int = 2) -> SubGraph:
    """Find the network around an accused person."""
    return get_entity_subgraph(f"accused_{accused_id}", hops=hops)


def search_entities(name: str, entity_type: str = None) -> list[GraphNode]:
    """Search for entities by name (fuzzy)."""
    G = get_graph()
    results = []
    name_lower = name.lower()

    for nid, data in G.nodes(data=True):
        if entity_type and data.get("label", "").lower() != entity_type.lower():
            continue
        node_name = data.get("name", "").lower()
        if name_lower in node_name or node_name in name_lower:
            results.append(GraphNode(
                id=nid, label=data.get("label", ""),
                properties={k: v for k, v in data.items() if k not in ("label", "display_name", "group")},
                display_name=data.get("display_name", nid),
                group=data.get("group", ""),
            ))

    return results[:50]  # Limit results
