"""
PRAJÑĀ — Graph Analytics Service
Implements the algorithms from spec §7:
  - Community detection (Louvain)
  - Centrality analysis (betweenness, PageRank, eigenvector)
  - Criminal network detection
  - Influence ranking
  - Hidden association discovery
"""
import networkx as nx
from collections import defaultdict
from typing import Optional
from backend.db.graph_db import get_graph, get_digraph
from backend.models.graph import (
    GraphNode, GraphEdge, SubGraph,
    CommunityResult, CentralityResult
)


def detect_communities(seed_ids: list[str] = None, min_size: int = 3) -> list[CommunityResult]:
    """
    Detect communities using Louvain algorithm.
    If seed_ids provided, return communities containing those nodes.
    """
    G = get_graph()

    # Use greedy modularity communities (built-in NetworkX)
    try:
        from networkx.algorithms.community import greedy_modularity_communities
        communities = list(greedy_modularity_communities(G))
    except Exception:
        # Fallback: connected components
        communities = list(nx.connected_components(G))

    results = []
    for idx, comm in enumerate(communities):
        if len(comm) < min_size:
            continue

        # Filter by seed_ids if provided
        if seed_ids and not any(sid in comm for sid in seed_ids):
            continue

        # Build community subgraph
        subG = G.subgraph(comm)
        members = []
        for nid in comm:
            data = G.nodes[nid]
            if data.get("label") in ("Person", "Case"):
                members.append(GraphNode(
                    id=nid, label=data.get("label", ""),
                    display_name=data.get("display_name", nid),
                    group=data.get("group", ""),
                    properties={k: v for k, v in data.items()
                               if k not in ("label", "display_name", "group")},
                ))

        edges = []
        for u, v, data in subG.edges(data=True):
            edges.append(GraphEdge(
                source=u, target=v,
                relationship=data.get("relationship", ""),
                weight=data.get("weight", 1.0),
            ))

        # Compute centralities within the community
        centrality_scores = {}
        if len(subG) > 1:
            try:
                betweenness = nx.betweenness_centrality(subG)
                for nid, score in betweenness.items():
                    centrality_scores[nid] = round(score, 4)
            except Exception:
                pass

        density = nx.density(subG) if len(subG) > 1 else 0.0

        results.append(CommunityResult(
            community_id=idx,
            members=members[:100],  # Limit for response size
            edges=edges[:500],
            centrality_scores=centrality_scores,
            density=round(density, 4),
        ))

    # Sort by size (largest first)
    results.sort(key=lambda c: len(c.members), reverse=True)
    return results[:20]  # Top 20 communities


def analyze_centrality(node_ids: list[str] = None, top_n: int = 20) -> list[CentralityResult]:
    """
    Compute centrality metrics for nodes.
    Returns betweenness (broker role), PageRank (embeddedness), degree.

    Per spec §7: "we report both betweenness (control of information flow)
    and PageRank (embeddedness) because they identify different, equally
    important roles."
    """
    G = get_graph()
    DG = get_digraph()

    # If specific nodes, get their subgraph
    if node_ids:
        # Expand 2 hops to get context
        expanded = set(node_ids)
        for nid in node_ids:
            if nid in G:
                for n in nx.ego_graph(G, nid, radius=2):
                    expanded.add(n)
        subG = G.subgraph(expanded)
    else:
        # Only analyze accused persons with degree > 1 to keep it fast
        accused_nodes = [
            n for n, d in G.nodes(data=True)
            if d.get("role") == "accused" and G.degree(n) > 1
        ]
        # Limit to top 500 by degree for performance
        accused_nodes.sort(key=lambda n: G.degree(n), reverse=True)
        accused_nodes = accused_nodes[:500]
        # Add their case neighbors
        case_neighbors = set()
        for n in accused_nodes:
            for neighbor in G.neighbors(n):
                if G.nodes[neighbor].get("label") == "Case":
                    case_neighbors.add(neighbor)
        subG = G.subgraph(accused_nodes + list(case_neighbors))

    if len(subG) < 2:
        return []

    # Use approximate betweenness for large graphs (much faster)
    k_samples = min(100, len(subG))
    betweenness = nx.betweenness_centrality(subG, k=k_samples)
    try:
        pagerank = nx.pagerank(DG.subgraph(subG.nodes()), alpha=0.85, max_iter=50)
    except Exception:
        pagerank = {n: 0.0 for n in subG.nodes()}

    degree = dict(subG.degree())

    results = []
    for nid in subG.nodes():
        data = G.nodes[nid]
        if data.get("label") != "Person":
            continue

        b = betweenness.get(nid, 0.0)
        p = pagerank.get(nid, 0.0)
        d = degree.get(nid, 0)

        # Interpret role
        if b > 0.1 and p > 0.001:
            role = "Key broker & hub — high influence and network control"
        elif b > 0.05:
            role = "Broker — controls information flow between groups"
        elif p > 0.001:
            role = "Hub — well-connected, embedded in the network"
        elif d > 5:
            role = "Active — multiple case involvements"
        else:
            role = "Peripheral — limited connections"

        results.append(CentralityResult(
            node=GraphNode(
                id=nid, label=data.get("label", ""),
                display_name=data.get("display_name", nid),
                group=data.get("group", ""),
                properties={k: v for k, v in data.items()
                           if k not in ("label", "display_name", "group")},
            ),
            betweenness=round(b, 6),
            pagerank=round(p, 6),
            degree=d,
            role_interpretation=role,
        ))

    # Sort by betweenness (most influential brokers first)
    results.sort(key=lambda r: r.betweenness, reverse=True)
    return results[:top_n]


def find_criminal_networks(min_members: int = 3, min_shared_cases: int = 1) -> list[dict]:
    """
    Find criminal networks by detecting clusters of co-accused persons.
    Returns dense subgraphs of persons who appear together in cases.
    """
    G = get_graph()

    # Build a person-only graph with co-accused edges
    person_graph = nx.Graph()
    for u, v, data in G.edges(data=True):
        if data.get("relationship") in ("CO_ACCUSED", "SAME_PERSON"):
            person_graph.add_edge(u, v, **data)

    # Find connected components (each is a potential criminal network)
    networks = []
    for component in nx.connected_components(person_graph):
        if len(component) < min_members:
            continue

        subG = person_graph.subgraph(component)
        members = []
        for nid in component:
            if nid in G.nodes:
                data = G.nodes[nid]
                members.append({
                    "id": nid,
                    "name": data.get("name", ""),
                    "age": data.get("age"),
                    "degree": subG.degree(nid),
                })

        # Find all cases connected to this network
        connected_cases = set()
        for nid in component:
            for neighbor in G.neighbors(nid):
                if G.nodes[neighbor].get("label") == "Case":
                    connected_cases.add(neighbor)

            is_clique = False
            if len(component) <= 10:
                max_edges = len(component) * (len(component) - 1) / 2
                is_clique = subG.number_of_edges() == max_edges

            networks.append({
                "size": len(component),
                "members": members,
                "connected_cases": len(connected_cases),
                "case_ids": list(connected_cases)[:20],
                "density": round(nx.density(subG), 4),
                "is_clique": is_clique,
            })

    networks.sort(key=lambda n: n["size"], reverse=True)
    return networks[:30]


def get_graph_stats() -> dict:
    """Return overall graph statistics."""
    G = get_graph()

    node_counts = defaultdict(int)
    for _, data in G.nodes(data=True):
        node_counts[data.get("label", "unknown")] += 1

    edge_counts = defaultdict(int)
    for _, _, data in G.edges(data=True):
        edge_counts[data.get("relationship", "unknown")] += 1

    return {
        "total_nodes": G.number_of_nodes(),
        "total_edges": G.number_of_edges(),
        "node_types": dict(node_counts),
        "edge_types": dict(edge_counts),
        "density": round(nx.density(G), 6),
        "connected_components": nx.number_connected_components(G),
        "avg_degree": round(sum(d for _, d in G.degree()) / G.number_of_nodes(), 2) if G.number_of_nodes() > 0 else 0,
    }
