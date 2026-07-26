# PRAJÑĀ — Part 2 (Sections 11–20 + Output Artifacts)
### Karnataka State Police Crime Intelligence Operating System · DATATHON 2026

---

## 11. Geospatial intelligence

| Capability | Method | Officer value |
|---|---|---|
| **Heatmaps** | Kernel Density Estimation over PostGIS points | Where crime concentrates now |
| **Hotspots** | Getis-Ord Gi* (statistically significant hot/cold spots) | Distinguishes *real* clusters from random noise — a KDE blob isn't proof; Gi* gives significance |
| **Route analysis** | Vehicle SEEN_AT edges + road-network shortest path | Reconstruct likely escape/movement corridors |
| **Patrol optimization** | Risk-weighted coverage (max-coverage / p-median over predicted risk) | Allocate limited beats to maximize expected-crime coverage |
| **District comparison** | Rate-normalized choropleths (per capita, not raw counts) | Fair comparison across unequal populations |
| **Station comparison** | Benchmarking with clearance-rate + workload normalization | Performance context, not naive counts |
| **Cluster evolution** | Time-sliced ST-DBSCAN, animated | Watch a hotspot form, migrate, dissolve |

**Design note:** always normalize by exposure (population/footfall). Raw-count maps just re-draw the population map and mislead resource allocation.

---

## 12. Explainable AI (XAI) — explanation is a first-class output

Every prediction/answer returns a structured explanation object:

```json
{
  "claim": "Ward 42 is high-risk for chain-snatching next 72h",
  "why": "3 near-repeat incidents in 9 days within 400m; matches festival-eve pattern",
  "evidence": ["FIR-2026-XX-1187", "FIR-2026-XX-1203", "FIR-2026-XX-1229"],
  "confidence": 0.78,
  "confidence_basis": "backtested precision@zone = 0.71 for this pattern",
  "historical_examples": ["Dasara 2025 same-ward cluster (resolved)"],
  "supporting_stats": {"near_repeat_window_days": 14, "radius_m": 400},
  "alternative_hypotheses": ["Single mobile offender group vs multiple opportunistic"],
  "bias_indicators": {"reporting_bias_flag": true, "note": "high-CCTV ward → higher detection, not necessarily higher crime"}
}
```

- **Why:** template + SHAP feature attributions (for ML) and graph-path evidence (for graph claims).
- **Evidence:** literal source FIR/node IDs, clickable to the record.
- **Confidence + basis:** never a bare number — tied to backtested performance for that pattern class.
- **Alternative hypotheses:** forces the officer to consider competing explanations (guards against tunnel vision, a documented investigative failure mode).
- **Bias indicators:** flags reporting bias, over-policing feedback, small-sample instability. This is what makes the tool *court-defensible* and *ethically deployable*.

---

## 13. Voice AI (Kannada + English, field-grade)

```
Mic → VAD (voice activity) → ASR
      ├─ Kannada model (fine-tuned Indic ASR)
      ├─ English (Indian-accent) model
      └─ code-switch handling (mixed utterances)
   → transliteration/normalization → NL Engine (§5)
   → answer → TTS (Kannada/English) → speaker
```

- **STT:** fine-tuned open Indic ASR (e.g., IndicWhisper/Conformer) on police-domain vocabulary (statute names, place names, MO terms) — generic ASR mangles "IPC 379" and Karnataka toponyms.
- **Kannada + English + code-switch:** many officers mix languages mid-sentence; the pipeline detects and handles it rather than forcing one language.
- **Speaker identification:** diarization for multi-person field recordings (statement recording) and to attribute who asked what in the audit log.
- **Noise robustness:** field audio augmentation (traffic, crowd) in training; spectral denoise front-end.
- **TTS:** natural Kannada voice for read-back; critical for eyes-free field use.
- **Voice commands:** wake-word + a constrained command grammar for high-frequency actions ("look up this number," "read the last FIR").

**Why voice matters strategically:** it's the difference between "a tool analysts use in the office" and "a tool 1100 stations actually adopt." Adoption is the real KPI.

---

## 14. Security (Zero-Trust, policing-grade)

| Control | Implementation |
|---|---|
| **RBAC + ABAC** | Role (SI/Inspector/SP/Analyst) *and* attributes (jurisdiction, case assignment) gate every query. An SI sees their station's scope; cross-jurisdiction needs elevation. |
| **Encryption** | TLS 1.3 in transit; AES-256 at rest; field-level encryption for PII (names, phones, Aadhaar-like IDs) in a separate key-managed vault. |
| **Audit logs** | Immutable, append-only log of *every* query, who ran it, what records were touched, what was exported. Tamper-evident (hash-chained). |
| **Zero Trust** | No implicit trust by network location; every request re-authenticated + re-authorized; least privilege by default. |
| **Authentication** | MFA + SSO integration with police identity systems; session binding to device. |
| **Authorization** | Policy-as-code (OPA/Rego) evaluated per request; deny-by-default. |
| **Data masking** | Victim/witness identities masked by default; unmask requires role + logged justification ("break-glass" with audit). |
| **Sensitive-info protection** | Special categories (sexual offenses, minors — POCSO) get stricter access + auto-redaction in reports. |
| **AI misuse prevention** | Rate/anomaly detection on usage (e.g., an officer bulk-querying people unrelated to their cases → alert); prompt-injection defense; no free-form DB writes from LLM; export watermarking. |

**Principle:** in policing, *misuse of a correct answer* is as dangerous as a wrong answer. Access governance is a feature, not an afterthought.

---

## 15. Investigator dashboard

A **linked-views** workspace — click an entity anywhere and every panel refocuses on it.

```
┌─────────────────────────────────────────────────────────────────┐
│  🎙 Ask PRAJÑĀ  [ type or speak — kn/en ]              👤 SI Rao  │
├──────────────┬───────────────────────────┬───────────────────────┤
│ CASE EXPLORER│      GRAPH CANVAS          │   MAP (hotspots)      │
│ FIR list,    │  interactive network:      │  KDE heat + Gi* zones │
│ filters,     │  drag/expand nodes,        │  vehicle routes       │
│ MO tags      │  path-highlight, cluster   │  patrol overlay       │
├──────────────┴───────────────────────────┴───────────────────────┤
│ TIMELINE / CRIME EVOLUTION REPLAY  ◄──────►  scrub time           │
│ (events, edges appearing over time; animated network growth)      │
├───────────────────────────┬───────────────────────────────────────┤
│ EVIDENCE EXPLORER         │  RELATIONSHIP EXPLORER                 │
│ seized items, docs,       │  "how is A linked to B" path panel     │
│ semantic search results   │  with evidence + confidence            │
└───────────────────────────┴───────────────────────────────────────┘
```

- **Interactive map:** heatmaps, significant hotspots, route/patrol overlays.
- **Graph visualization:** expandable network, path highlighting, community coloring.
- **Timeline + crime-evolution replay:** scrub time to watch a network/hotspot evolve.
- **Case explorer / evidence explorer / relationship explorer:** each linked to the graph and map; every item traces to a source FIR.

---

## 16. Reports (PDF generation)

Templated, evidence-cited, auto-generated:

| Report | Contents |
|---|---|
| **Case summary** | Parties, timeline, links, seized items, current status — one page |
| **Investigation report** | Full narrative, network graph, evidence chain, hypotheses + confidence |
| **Crime analytics report** | Trends, hotspots, comparisons for a jurisdiction/period |
| **Executive dashboard (PDF)** | Weekly command brief: predicted hotspots, emerging clusters, KPIs |

Every report embeds source FIR IDs, generation timestamp, requesting officer, and a data-provenance footer. Rendering: server-side HTML→PDF (headless Chromium / WeasyPrint) from structured data — never free-text LLM prose without cited sources.

---

## 17. Technology stack (recommended, with rationale)

| Layer | Recommendation | Why (vs alternatives) |
|---|---|---|
| **Frontend** | React + TypeScript; Mapbox GL/deck.gl (maps); Cytoscape.js / Sigma.js (graph); Recharts | deck.gl handles large geo point clouds; Cytoscape is the mature graph-viz choice |
| **Backend** | Python (FastAPI) for AI/ML; Node optional for realtime | FastAPI = async + typed + fast to build in hackathon |
| **LLM** | Self-hosted open weights: Llama-3.x-70B / Mistral / **Qwen2.5** class; **fine-tune for NL→Cypher/SQL**; embeddings via BGE/E5-multilingual (Kannada) | On-prem mandatory (data sovereignty); open weights avoid vendor lock + data egress |
| **Graph DB** | **Neo4j** (with GDS library) or **Memgraph** (faster, streaming) | GDS ships the exact algos in §7; Memgraph if realtime CDR streaming needed |
| **Vector DB** | **Milvus** (scale) or **pgvector** (simplicity, colocated with warehouse) | pgvector for MVP; Milvus for state-scale |
| **Warehouse/RDB** | **PostgreSQL + PostGIS**; **ClickHouse** for heavy OLAP | PostGIS is the gold standard for GIS; ClickHouse for fast aggregates at scale |
| **Streaming** | **Kafka** + Debezium (CDC) | Ingest FIR/CDR feeds continuously |
| **Orchestration** | **LangGraph** (agent graph) + Airflow/Dagster (data pipelines) | LangGraph gives explicit, inspectable agent state machines (better than opaque agent frameworks) |
| **GIS** | PostGIS + GeoServer | Standards-based |
| **Cloud/Deploy** | **GovCloud / on-prem Kubernetes**; air-gapped option | Data cannot leave state control |
| **Monitoring** | Prometheus + Grafana; LLM tracing (Langfuse); model drift monitors | Observability for both infra and model quality |
| **Security** | Keycloak (SSO/MFA), OPA (policy), Vault (secrets/field-encryption keys) | Policy-as-code + secrets management |
| **ASR/TTS** | IndicWhisper/Conformer (Kannada ASR), Indic TTS (Coqui/AI4Bharat) | Purpose-built Indic speech |

**Explicit recommendation where it matters:** for the reasoning core, **fine-tune a mid-size open model on NL→Cypher and NL→SQL for the crime schema** rather than relying on a giant general model via API. Smaller + fine-tuned = faster, cheaper, on-prem, and *more accurate on our schema* — and it never leaks data.

---

## 18. Innovation — features other teams won't think of

| Feature | What it is | Why it's novel/valuable |
|---|---|---|
| **Crime DNA** | A compact vector "fingerprint" of a case's MO (method + target + timing + spatial signature). | Enables instant "cases with this DNA" matching → serial-offender linkage across 1100 stations. It's the biometric of *behavior*. |
| **Crime Evolution Replay** | Time-scrubbable animation of how a network/hotspot formed. | Turns static data into a *story* an officer and a court can follow; reveals *when* a group activated. |
| **Agentic Investigation Copilot ("AI Detective Mode")** | The system *proposes the next investigative step* ("you haven't checked the co-owner of this vehicle"), not just answers. | Shifts from reactive Q&A to proactive investigation partner. |
| **Digital Twin of Karnataka Crime + Simulation Engine** | A live graph model of state crime you can run "what-if" on ("if we add 2 patrols to Ward 42, expected displacement?"). | Lets command test interventions *before* spending resources; accounts for crime displacement (a real, under-modeled effect). |
| **Predictive Patrol Planner** | Converts risk predictions into concrete, fair beat schedules. | Closes the loop from prediction → action; includes fairness constraint to prevent over-policing. |
| **Case Timeline Generator** | Auto-builds a chronological, cited timeline from scattered FIR facts. | Saves hours of manual chronology assembly; court-ready. |
| **Investigation Strategy Generator** | Given a case, suggests a prioritized evidence-gathering plan grounded in similar solved cases. | Transfers institutional knowledge to junior officers. |
| **Evidence Confidence Score** | Scores strength/consistency of the evidence chain, flags gaps/contradictions. | Prevents weak-case escalation; strengthens charge sheets. |

**Why these win:** they move up the value chain from *retrieval* (what everyone builds) to *reasoning, foresight, and action* — while staying grounded and explainable. Crime DNA + Evolution Replay + Detective Mode is a demo no keyword-chatbot can touch.

---

## 19. Evaluation metrics

| Metric | Target / method |
|---|---|
| **Answer accuracy** | Exact-match / F1 on a labeled NL→answer test set (curated by domain officers) |
| **NL→query correctness** | Execution accuracy (does generated SQL/Cypher return the right rows) on held-out queries |
| **Latency** | p95 < 3s for retrieval answers; < 10s for heavy graph analytics |
| **Precision / Recall** | For link-discovery & pattern detection vs analyst-labeled ground truth |
| **Graph quality** | Entity-resolution precision/recall (are merged identities correct?); edge provenance coverage |
| **Prediction quality** | Backtested precision@zone/time, PAI (Prediction Accuracy Index) for hotspots, AUC for repeat-offender/victim |
| **Hallucination rate** | % of claims without valid evidence (target → 0; Verifier enforces) |
| **Explainability score** | Human-rated: can an officer act on the explanation? + faithfulness of SHAP/path attributions |
| **Fairness** | Disparity metrics across region/community; feedback-loop drift monitor |
| **Officer satisfaction** | Task-completion time reduction, SUS usability score, adoption rate across stations |

**Headline metric to pitch:** *"reduces multi-hop investigation lookup from ~hours across tabs to <10 seconds, with zero unsourced claims."*

---

## 20. Hackathon strategy — MVP now, vision forever

Ranked so a small team ships something *demo-devastating* in limited time while showing a grand arc.

| Tier | Features | Rationale |
|---|---|---|
| **MUST HAVE (build first, the demo core)** | (1) Tri-store on a *sample* dataset; (2) NL→SQL + NL→Cypher hybrid; (3) Entity resolution on name/phone/vehicle; (4) Graph canvas + link discovery; (5) Citations/grounding + Verifier; (6) Kannada+English text (voice optional stretch) | This alone beats every "SQL chatbot." Grounded multi-hop link discovery is the wow. |
| **HIGH IMPACT (build if time)** | (7) Crime DNA MO-similarity / serial-offender linkage; (8) Hotspot map (KDE + Gi*); (9) XAI explanation object; (10) PDF case summary; (11) Voice (Kannada STT/TTS) | Each is a distinct "wow" slide; voice drives the adoption story. |
| **BONUS** | (12) Crime Evolution Replay; (13) Predictive hotspot (backtested); (14) Investigation Copilot next-step suggestions | Elevates from tool to partner. |
| **MOONSHOT (pitch as vision, don't build)** | (15) Digital Twin + Simulation Engine; (16) Predictive Patrol Planner with fairness; (17) State-scale deployment across 1100 stations | Shows judges you're thinking like a founder, not a coder. |

**Build order for a 24–48h hackathon:** data model + seed sample data → entity resolution → graph + hybrid NL query → grounding/Verifier → graph canvas UI → Crime DNA → hotspot map → voice → PDF → replay. Freeze scope at MUST + 2 HIGH-IMPACT; rehearse the demo.

---

# OUTPUT ARTIFACTS

## A. Knowledge graph schema (property-graph, illustrative)

```
(:Person {id, canonical_name, aliases[], dob?, gender?, address_ref, risk_score, provenance[]})
(:FIR {id, number, station_id, ipc_bns_sections[], date, mo_text, mo_vector_ref, status})
(:Crime {id, type, subtype})
(:Vehicle {id, reg_no, make, model, color})
(:Phone {id, number, imei?})
(:Address {id, text, geo_point, ward, district})
(:PoliceStation {id, name, district, geo_point})
(:Weapon {id, type, description})
(:Organization {id, name, kind:"gang|company"})
(:Evidence {id, type, description, fir_id})
(:FinancialAccount {id, masked_no, bank})
(:GeoLocation {id, geo_point, ward, district})
(:TimeWindow {id, start, end})

// relationships (all with {valid_from, valid_to, confidence, source_fir})
(Person)-[:ACCUSED_IN|VICTIM_IN|WITNESS_IN|COMPLAINANT_IN]->(FIR)
(FIR)-[:ABOUT]->(Crime)   (FIR)-[:REGISTERED_AT]->(PoliceStation)
(FIR)-[:OCCURRED_AT]->(GeoLocation)   (FIR)-[:OCCURRED_DURING]->(TimeWindow)
(FIR)-[:SEIZED]->(Evidence)   (Crime)-[:USED_WEAPON]->(Weapon)
(Person)-[:USES]->(Phone)   (Phone)-[:CALLED {ts,duration}]->(Phone)
(Person)-[:OWNS]->(Vehicle)   (Vehicle)-[:SEEN_AT {ts}]->(GeoLocation)
(Person)-[:LIVES_AT]->(Address)   (Person)-[:ASSOCIATE_OF {weight}]->(Person)
(Person)-[:MEMBER_OF]->(Organization)
(Person)-[:HOLDS]->(FinancialAccount)-[:TRANSFER {amount,ts}]->(FinancialAccount)
```

## B. Relational/warehouse schema (core tables, abridged)

```sql
-- fir: one row per FIR
fir(fir_id PK, fir_number, station_id FK, crime_type, ipc_bns_sections TEXT[],
    occurred_at TIMESTAMPTZ, registered_at TIMESTAMPTZ, ward, district,
    geo GEOGRAPHY(POINT), mo_text TEXT, status, created_by)
-- person + role link (entity-resolved canonical persons)
person(person_id PK, canonical_name, aliases TEXT[], dob, gender, address_id FK, risk_score)
fir_person_role(fir_id FK, person_id FK, role ENUM('accused','victim','witness','complainant'))
vehicle(vehicle_id PK, reg_no, make, model, color)
phone(phone_id PK, number, imei)
seizure(evidence_id PK, fir_id FK, type, description)
-- link tables enable warehouse joins; graph mirrors these as edges
person_phone(person_id, phone_id) ; person_vehicle(person_id, vehicle_id)
cdr(call_id PK, caller_phone FK, callee_phone FK, ts, duration)  -- feeds call graph
```

## C. API structure (REST, abridged)

```
POST /v1/ask                { query, lang, session_id }        → {answer, evidence[], confidence, viz_spec}
POST /v1/ask/voice          { audio, lang }                    → {transcript, answer, tts_audio_url}
GET  /v1/entity/{id}                                            → canonical entity + provenance
GET  /v1/entity/{id}/links?hops=2&via=phone,vehicle            → subgraph
POST /v1/graph/path         { from, to, max_hops }              → shortest evidence path
POST /v1/graph/community    { seed_ids }                        → community + centralities
POST /v1/pattern/similar    { fir_id }                          → serial/behaviorally similar cases (Crime DNA)
GET  /v1/geo/hotspots?district=&window=                        → GeoJSON (KDE + Gi*)
POST /v1/predict/hotspot    { district, horizon_h }            → cells + confidence + XAI
POST /v1/report/case/{fir_id}                                   → PDF url
GET  /v1/audit?officer=&from=&to=                              → audit trail (admin only)
// every endpoint: authz-gated (RBAC/ABAC), logged, returns provenance
```

## D. ML pipeline (flow)

```
Raw feeds → CDC/Kafka → clean/normalize → Entity Resolution (blocking → pairwise
match model → clustering into canonical IDs) → feature store (spatial, temporal,
network, MO-embedding features) →
  ├─ train: hotspot ST-GNN, repeat-offender survival, MO embedder, link-predictor
  ├─ eval: temporal backtest + fairness audit + SHAP attributions
  └─ serve: model registry → inference API → XAI wrapper → Verifier → UI
Feedback: officer thumbs-up/down + outcome labels → retraining queue (human-in-loop)
```

## E. User journey (rural SI, voice)

```
1. SI recovers a bike at a checkpoint, unsure if it's linked to anything.
2. Speaks (Kannada): "ಈ ಬೈಕ್ ನಂಬರ್ KA-01-XX-1234 ಬೇರೆ ಕೇಸ್‌ಗಳಲ್ಲಿ ಇದೆಯಾ?"
3. STT → NL engine → NL→Cypher (vehicle 2-hop expand) → graph.
4. Finds: vehicle OWNS←Person, Person ACCUSED_IN 2 chain-snatching FIRs in another district.
5. Answer (spoken + card): "Yes — registered to Rajesh (FIR-...-1187, FIR-...-1229, Bengaluru South).
   Confidence high; both cases open. [tap to view links]" — with citations.
6. SI taps → graph canvas → escalates to that district. Every step audit-logged.
```

## F. Sample conversations

**Conversation 1 — multi-hop link discovery (English, analyst)**
```
Analyst: How is Suresh (this FIR's accused) connected to the Chikpet gold-loan robbery?
PRAJÑĀ:  Shortest link found (2 hops):
         Suresh —USES→ Phone(98••••21) —CALLED→ Phone(99••••07) —USED_BY→ Ramesh,
         who is ACCUSED_IN the Chikpet robbery (FIR-2026-BLR-3341).
         Confidence 0.82 (call edge from CDR, 14 calls, 3 in 48h before the robbery).
         [cited: FIR-...-3341, CDR batch #...]  Alternative: could be unrelated contact — recommend verifying call context.
         Want me to expand the network around both phones?
```

**Conversation 2 — Crime DNA / serial offender (mixed language)**
```
Officer: ಈ ಕೇಸ್ MO — "rear window, CCTV disabled, only gold taken" — ಇಂಥಾ ಬೇರೆ cases ಇವೆಯಾ?
PRAJÑĀ:  Found 4 behaviorally similar unsolved cases (Crime DNA match > 0.86),
         across Bengaluru South, Mysuru, Mandya, over 5 months — likely one serial offender.
         Common signature: forced rear entry + camera tampering + gold-only.
         [FIR-1187, FIR-1442, FIR-1901, FIR-2233]  Shall I build the timeline + a linkage report?
```

**Conversation 3 — predictive + XAI (SP, executive)**
```
SP: Where should I focus patrols this weekend in my district?
PRAJÑĀ: Top predicted risk: Ward 42 (chain-snatching, next 72h, confidence 0.78).
        Why: 3 near-repeat incidents in 9 days within 400m + festival-eve pattern.
        Bias note: Ward 42 has dense CCTV → higher detection; treat as prioritization, not certainty.
        Suggested: +2 evening beats 6–9pm. Expected coverage gain shown on map. [generate PDF brief?]
```

## G. Pitch (the 60-second version)

> "SCRB has the data to solve crimes — but it's trapped in 1100 disconnected silos and answerable only by SQL experts. Investigators lose leads not because the link isn't in the data, but because no human can join 1100 stations in their head. **PRAJÑĀ is a Crime Intelligence Operating System**: ask a question in Kannada or English, by voice, and it reasons across a temporal knowledge graph to surface hidden links, similar serial cases via *Crime DNA*, and explainable hotspot forecasts — every answer cited to source FIRs, every prediction carrying confidence, alternatives, and bias flags. It never decides; it makes your best investigator's instinct available to every officer, in seconds. Not a chatbot. An intelligence partner."

## H. Demo plan (7 minutes)

```
0:00  Hook — "watch me solve a link no dashboard could." (voice query, Kannada)
1:00  Multi-hop link discovery live → graph canvas lights up, click to source FIR.
2:30  Crime DNA → 1 case → 4 similar serial cases surfaced; build linkage report.
4:00  Hotspot map + predictive forecast with XAI panel (why + confidence + bias flag).
5:00  Crime Evolution Replay — scrub time, watch a gang network form. (the "whoa")
6:00  One-click PDF case brief (cited). Close on architecture + roadmap slide.
6:45  Line: "grounded, bilingual, explainable, and it shows its work — every time."
```
Have a **fallback recorded video** of each live step in case of network failure.

## I. Future roadmap

| Horizon | Milestones |
|---|---|
| **0–3 months (post-hackathon pilot)** | Deploy on 1 district's real (secured) data; entity-resolution tuning; officer feedback loop; audit + RBAC hardening. |
| **3–9 months** | Voice at scale; Crime DNA statewide; predictive hotspots with live backtesting; ICJS/court disposition integration; fairness monitoring dashboard. |
| **9–18 months** | Digital Twin + Simulation; Predictive Patrol Planner (with displacement modeling); cyber-fraud wave detection (1930/NCRP feeds); cross-state intelligence (with legal framework). |
| **18+ months** | Continual-learning models; federated intelligence across states; autonomous *investigation-copilot* suggestions validated by outcome data; formal court-admissibility certification of the evidence-chain reports. |

---

### Closing note
Every design choice above is anchored to two ideas judges reward: **(1)** the intelligence is in the *graph and the reasoning over time*, not in a SQL box; and **(2)** in policing, an answer is only usable if it is **grounded, explainable, bias-aware, and access-governed**. Build the MUST-HAVE tier well, rehearse the demo, and pitch the moonshots as vision.
