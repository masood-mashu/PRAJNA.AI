"""
PRAJÑĀ — Pydantic models for graph queries, responses, and analytics.
"""
from pydantic import BaseModel, Field
from typing import Optional, Any


class GraphNode(BaseModel):
    """A node in the knowledge graph."""
    id: str
    label: str  # Person, Case, Vehicle, Phone, Station, etc.
    properties: dict[str, Any] = {}
    # For visualization
    display_name: str = ""
    group: str = ""  # For coloring in graph canvas


class GraphEdge(BaseModel):
    """An edge in the knowledge graph."""
    source: str
    target: str
    relationship: str  # ACCUSED_IN, VICTIM_IN, REGISTERED_AT, etc.
    properties: dict[str, Any] = {}
    weight: float = 1.0


class SubGraph(BaseModel):
    """A subgraph result — nodes + edges for the graph canvas."""
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    metadata: dict[str, Any] = {}


class PathResult(BaseModel):
    """Shortest path between two entities."""
    path: list[GraphNode] = []
    edges: list[GraphEdge] = []
    total_hops: int = 0
    confidence: float = 0.0
    evidence: list[str] = []  # Source FIR IDs


class CommunityResult(BaseModel):
    """Community detection result."""
    community_id: int
    members: list[GraphNode] = []
    edges: list[GraphEdge] = []
    centrality_scores: dict[str, float] = {}  # node_id → score
    density: float = 0.0


class CentralityResult(BaseModel):
    """Centrality analysis result."""
    node: GraphNode
    betweenness: float = 0.0
    pagerank: float = 0.0
    degree: int = 0
    role_interpretation: str = ""  # "broker", "hub", "peripheral"
