# PRAJNA - Crime Intelligence Operating System

**Karnataka State Police Datathon 2026**

> AI-powered Crime Intelligence Operating System with natural language querying, knowledge graph analytics, geospatial hotspot detection, and explainable AI.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       Frontend (Vite + React)                   │
│  ┌───────────┬──────────────┬──────────┬──────────────────────┐ │
│  │ Chat/NL   │ Graph Canvas │ Crime    │ Timeline / Case      │ │
│  │ Query     │ (Cytoscape)  │ Map      │ Explorer             │ │
│  │ Panel     │              │ (Leaflet)│ (Recharts)           │ │
│  └───────────┴──────────────┴──────────┴──────────────────────┘ │
└───────────────────────┬─────────────────────────────────────────┘
                        │ REST API
┌───────────────────────┴─────────────────────────────────────────┐
│                  Backend (FastAPI + Python)                      │
│  ┌────────────┬──────────────┬──────────────┬─────────────────┐ │
│  │ NL Engine  │ Graph        │ Hotspot      │ XAI             │ │
│  │ (Gemini +  │ Analytics    │ Detection    │ (Explainable    │ │
│  │  rule-     │ (NetworkX)   │ (KDE + Gi*)  │  AI wrapper)    │ │
│  │  based)    │              │              │                 │ │
│  └─────┬──────┴──────┬───────┴──────┬───────┴─────────────────┘ │
│        │             │              │                           │
│  ┌─────┴─────┐ ┌─────┴──────┐ ┌────┴────┐                     │
│  │ SQLite    │ │ NetworkX   │ │ FTS5    │                     │
│  │ (CCTNS    │ │ (Knowledge │ │ (MO     │                     │
│  │  schema)  │ │  Graph)    │ │  search)│                     │
│  └───────────┘ └────────────┘ └─────────┘                     │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Generate Data (if needed)
```bash
python generate_data.py --cases 5000
```

### 2. Start Backend
```bash
python run.py
# Or manually:
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### 3. Start Frontend
```bash
cd frontend
npm install
npm run dev
```

### 4. Open Dashboard
- **Dashboard**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

### 5. (Optional) Add Gemini API Key
For enhanced NL→SQL generation, add your Gemini API key to `.env`:
```
GEMINI_API_KEY=your_key_here
```

## Features

### Natural Language Querying
Ask questions in English, Kannada, or mixed language:
- "How many cases by district?"
- "Show criminal networks"
- "Find case 100"
- "Who are the most influential accused?"
- "Top 10 crime types"
- "Monthly crime trend"

### Knowledge Graph
- 33,000+ nodes, 46,000+ edges
- Person-Case-Station-District entity model
- Co-accused relationship inference
- Repeat offender detection via name matching
- Multi-hop traversal and shortest path analysis

### Graph Analytics
- **Community Detection** — Identify criminal gangs
- **Centrality Analysis** — Find kingpins (betweenness + PageRank)
- **Criminal Networks** — Auto-detect co-accused clusters
- **Shortest Path** — Evidence-linked entity connections

### Geospatial Intelligence
- KDE heatmap over Karnataka
- Getis-Ord Gi* statistically significant hotspot zones
- Dark CARTO basemap with 5,000+ crime points
- District-level crime choropleth

### Explainable AI (XAI)
Every response includes:
- Confidence score with visual bar
- Query type indicator (SQL/Graph/Semantic)
- Evidence tags linking to source FIRs
- Generated query transparency (see the SQL/Cypher executed)

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/ask` | POST | Natural language query |
| `/v1/cases` | GET | Case listing with filters |
| `/v1/cases/{id}` | GET | Full case detail |
| `/v1/entity/{id}/links` | GET | Subgraph expansion |
| `/v1/graph/path` | POST | Shortest evidence path |
| `/v1/graph/community` | POST | Community detection |
| `/v1/graph/centrality` | POST | Centrality analysis |
| `/v1/graph/networks` | GET | Criminal network detection |
| `/v1/graph/stats` | GET | Graph statistics |
| `/v1/geo/hotspots` | GET | Hotspot analysis |
| `/v1/geo/heatmap` | GET | Raw heatmap points |
| `/v1/geo/districts` | GET | District crime summary |
| `/v1/stats/overview` | GET | Dashboard statistics |

## Data Schema

Based on CCTNS (Crime and Criminal Tracking Network & Systems):
- **25 CSV tables** covering Cases, Accused, Victims, Stations, Districts, Acts, Sections, Arrests, Chargesheets
- **5,000 cases** across 31 districts, 1,125 stations, 12,364 accused

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React + TypeScript + Vite |
| Graph Viz | Cytoscape.js |
| Maps | Leaflet + CARTO dark tiles |
| Charts | Recharts |
| State | Zustand |
| Backend | FastAPI + Python |
| Database | SQLite + FTS5 |
| Graph Engine | NetworkX |
| NL Engine | Gemini API + rule-based fallback |
| Analytics | KDE, Gi*, Louvain, PageRank |
