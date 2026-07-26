# PRAJÑĀ — Karnataka State Police Crime Intelligence Operating System
### DATATHON 2026 · Intelligent Conversational AI for the KSP Crime Database
*(PRAJÑĀ = "insight/wisdom" in Sanskrit-Kannada; also a backronym: **P**olice **R**easoning & **A**nalytics via **J**oint **N**eural-graph **A**gents)*

> This is Part 1 (Sections 1–10). Part 2 covers Sections 11–20 plus all output artifacts (schemas, APIs, sample conversations, demo plan, pitch, roadmap).

---

## Guiding thesis (read this first)

Every other team will build "a chatbot that runs SQL on a crime table." We are deliberately **not** doing that. Text-to-SQL over a relational schema is the *floor*, not the product. The intelligence in policing does not live in rows — it lives in the **relationships between rows** and in **what those relationships imply over time**. Our differentiator is a system whose core substrate is a **temporal knowledge graph + agentic reasoning + explainability by construction**, with conversation as the *interface*, not the *engine*.

Three design commitments frame everything below:

1. **Grounded or silent.** Every answer is traceable to a record (FIR, node, edge, statute). No claim without a citation. This is non-negotiable in a policing context where an output can affect a person's liberty.
2. **Decision-support, never decision-maker.** The system generates *investigative hypotheses ranked by evidence*, not verdicts. Predictions carry confidence, alternative hypotheses, and bias flags. A human officer always acts.
3. **Bilingual and voice-first from day one.** An SI in a rural station should be able to *speak in Kannada* and get an answer read back — not fight an English form.

---

## 1. Problem understanding — the real pain, not the brochure version

SCRB aggregates data from 1100+ stations (largely via CCTNS/ICJS-style ingestion). The stated problem is "hard to query." The *real* problems, from an investigator's chair:

**A. The unit of investigation is the network, but the tools serve the row.**
An investigator rarely asks "how many thefts in Q3." They ask "who does this accused *know*, which of those people touched *other* cases, and what phone/vehicle/address links them?" Relational systems force a human to mentally reconstruct that graph by opening 40 FIRs in 40 tabs. Intelligence is lost in the gap between tables.

**B. Why dashboards fail.**
Dashboards answer *pre-decided* questions. They are frozen at build time. Real investigations generate *novel* questions hourly ("show me every 2-wheeler seen near these 3 chain-snatchings within 45 minutes"). A dashboard can't answer a question nobody anticipated. They also present aggregates that *hide* the individual anomalous case, which is exactly the case that matters.

**C. Why keyword search fails.**
FIRs are free-text, entered under time pressure, in mixed Kannada/English/transliteration. "Motorcycle," "bike," "two-wheeler," "ದ್ವಿಚಕ್ರ ವಾಹನ," "TVS," and a bike's registration number all refer to the same investigative concept. Keyword search matches strings, not meaning — so it silently misses the majority of relevant records. Names are worse: *Rajesh / Rajesha / ರಾಜೇಶ್ / Raj* are one person to an investigator and four rows to a search box.

**D. Why SQL-based systems fail (for the *user*, not the DBA).**
SQL requires (1) knowing the schema, (2) knowing the join paths, (3) writing correct syntax, and (4) doing it repeatedly for each follow-up. 1100 stations do not have SQL-fluent staff. Even for those who do, multi-hop relationship queries ("friend-of-a-friend who owns a flagged vehicle") are recursive graph traversals that relational SQL expresses badly and executes slowly. SQL also has *no notion of "similar to"* — it can't find behaviorally similar offenders.

**E. Why hidden intelligence is lost.**
Links exist in the data but were never *materialized*: the same phone number in two unrelated FIRs, the same address behind three aliases, a vehicle that appears as a witness's car in one case and an accused's escape vehicle in another. Nobody joins these by hand across 1100 stations. **The intelligence is present but latent.** Surfacing latent links is the single highest-value thing the platform can do.

**The reframing:** the job is not "make the database easier to query." It is *"turn a passive record archive into an active reasoning partner that surfaces connections and patterns a human would never find in time."*

---

## 2. Solution vision — a Crime Intelligence Operating System (CIOS)

Think of PRAJÑĀ as an **OS layer over all crime data**, not an app. An OS provides: a unified data substrate, a set of "system services" (search, reasoning, prediction, reporting), a permission model, and many "applications" (agents) that run on top. Conversation is the *shell* (like a terminal), but there are also graphical "windows" (maps, graph canvas, timelines).

**How a normal officer experiences it — three personas:**

- **Rural Sub-Inspector (voice, Kannada):** *"ಈ ಬೈಕ್ ನಂಬರ್ ಬೇರೆ ಯಾವ ಕೇಸ್‌ಗಳಲ್ಲಿ ಬಂದಿದೆ?"* ("Which other cases does this bike number appear in?") → spoken answer + a link card on their phone.
- **District Crime Analyst (screen):** types "compare chain-snatching trend in Bengaluru South vs North last 6 months, and show the top 5 connected offenders" → gets a chart, a hotspot map, and a mini network graph, each cell clickable to source FIRs.
- **SP/Commissioner (executive):** "Give me this week's early-warning brief for my district" → a one-page PDF with predicted hotspots, emerging clusters, and confidence, generated on demand.

**The mental model:** *"Google + a detective + an analyst + a translator, sitting inside the crime database, that shows its work and never acts on its own."*

---

## 3. System architecture (production-ready)

```
                          ┌───────────────────────────────────────────────┐
  DATA SOURCES            │  CCTNS/ICJS FIRs · Charge sheets · Arrest recs │
  (batch + stream)        │  CDR/IPDR feeds · Vehicle (VAHAN) · Prisons    │
                          │  Court dispositions · Cyber (1930/NCRP) · GIS  │
                          │  Emergency (112) calls · Field-officer voice   │
                          └───────────────────┬───────────────────────────┘
                                               │
                       ┌───────────────────────▼───────────────────────┐
   INGESTION           │  ETL / CDC (Kafka + Airflow/Dagster)           │
                       │  Schema mapping · PII vaulting · dedup keys     │
                       └───────────────────────┬───────────────────────┘
                                               │
                       ┌───────────────────────▼───────────────────────┐
   CLEANING &          │  Entity Resolution (name/phone/vehicle/addr)   │
   ENRICHMENT          │  Kannada NLP · NER · transliteration · geocode  │
                       │  Statute (IPC/BNS) normalization · MO tagging   │
                       └───────┬───────────────┬───────────────┬────────┘
                               │               │               │
              ┌────────────────▼──┐   ┌────────▼────────┐   ┌──▼───────────────┐
   STORAGE    │ KNOWLEDGE GRAPH   │   │ VECTOR DB       │   │ CRIME WAREHOUSE   │
   (tri-store)│ Neo4j/Memgraph    │   │ Milvus/pgvector │   │ Postgres+PostGIS  │
              │ entities+edges+   │   │ FIR text, MO,   │   │ / ClickHouse for  │
              │ temporal props    │   │ face/voice embs │   │ OLAP aggregates   │
              └────────┬──────────┘   └───────┬─────────┘   └────────┬──────────┘
                       └──────────────┬───────┴──────────────┬───────┘
                                      │  UNIFIED RETRIEVAL    │
                       ┌──────────────▼───────────────────────▼──────────┐
   REASONING CORE      │  LLM LAYER (self-hosted, guard-railed)           │
                       │  ├─ Query Planner / Router                       │
                       │  ├─ NL→SQL · NL→Cypher · NL→Vector               │
                       │  ├─ REASONING ENGINE (multi-hop, ReAct + verify) │
                       │  └─ AGENTIC ORCHESTRATOR (13 specialist agents)  │
                       └──────┬───────────────┬───────────────┬──────────┘
                              │               │               │
              ┌───────────────▼─┐   ┌─────────▼───────┐   ┌───▼─────────────┐
   ANALYTICS  │ GRAPH ANALYTICS │   │ PREDICTIVE ML   │   │ GEOSPATIAL      │
              │ GDS: community, │   │ hotspot, repeat │   │ hotspot/KDE,    │
              │ centrality, path│   │ offender, ST-GNN│   │ patrol optim.   │
              └───────┬─────────┘   └───────┬─────────┘   └───┬─────────────┘
                      └───────────────┬─────┴─────────────────┘
                       ┌──────────────▼───────────────┐
   EXPLAINABILITY      │  XAI + PROVENANCE + AUDIT     │  ← wraps every output
                       └──────────────┬───────────────┘
                                      │
   PRESENTATION  ┌───────────────┬────▼─────┬────────────────┬──────────────┐
                 │ Conversational│ Graph/Map│ Timeline/Replay│ PDF Reports  │
                 │ (text+voice)  │ canvas   │ visualizer     │ generator    │
                 └───────────────┴──────────┴────────────────┴──────────────┘
                 ┌──────────────────────────────────────────────────────────┐
   CROSS-CUTTING │ Zero-Trust security · RBAC/ABAC · encryption · audit log  │
                 └──────────────────────────────────────────────────────────┘
```

**Component notes (why each exists):**
- **Tri-store, not one DB.** Graph for relationships, vector for "similar/meaning," warehouse for fast aggregates. Each does what it's best at; the retrieval layer fuses them. A single store forces compromises that kill either recall (SQL) or speed (graph aggregates).
- **Self-hosted LLM.** Crime data cannot leave state-controlled infrastructure. We run open-weight models (see §17) on-prem/GovCloud. No data egress.
- **XAI wraps outputs, not just models** — provenance is attached at the retrieval layer so even "chatty" answers carry sources.

---

## 4. AI architecture — multi-agent, orchestrated

A single monolithic prompt cannot investigate. We use a **supervisor-orchestrator** pattern: a Planner decomposes the request, routes sub-tasks to specialist agents, and a Verifier checks grounding before anything reaches the officer.

```
                 ┌────────────────────────────────────┐
   Officer ───►  │  PLANNER / ORCHESTRATOR (supervisor)│
   (NL/voice)    │  decompose → route → gather → verify│
                 └───┬───────────────────────────┬─────┘
        dispatches   │                           │  returns grounded answer
       ┌─────────────┴───────┬───────────┬───────┴──────────┐
       ▼             ▼        ▼           ▼                  ▼
  [Crime Analysis][Investigation][Graph Intel][Behavior Prof.][Hotspot]
       ▼             ▼        ▼           ▼                  ▼
  [Forecasting][Anomaly][Risk Assess.][Evidence Search][Policy Rec.]
       ▼             ▼        ▼
  [Report Gen.][Kannada/Translate][Voice]
                 │
       ┌─────────▼─────────┐
       │  VERIFIER / GUARD │  grounding check · PII policy · confidence gate
       └───────────────────┘
```

| Agent | Core responsibility | Primary tools/stores |
|---|---|---|
| **Crime Analysis** | Trends, comparisons, MO clustering, aggregate insight | Warehouse (SQL), vector (MO similarity) |
| **Investigation** | Multi-hop "who's connected to whom/what," builds case links | Graph (Cypher), entity resolution |
| **Graph Intelligence** | Runs GDS algos (community, centrality, path) and interprets them | Graph Data Science |
| **Behavior Profiling** | Offender MO signatures, escalation, victimology | Vector + criminology rules (§9) |
| **Hotspot Detection** | Spatial clusters, emerging zones | PostGIS, KDE/DBSCAN |
| **Forecasting** | Short-horizon risk (space-time), emerging gangs | ST-GNN / gradient-boost |
| **Report Generation** | Assembles case summaries, exec briefs → PDF | Templating + all sources |
| **Kannada/Translation** | Bidirectional Kannada↔English, transliteration, statute glossary | Indic NLP model |
| **Voice** | STT/TTS orchestration, speaker turn handling | ASR/TTS services |
| **Evidence Search** | Semantic retrieval across FIR text, seized-item logs | Vector + hybrid |
| **Anomaly Detection** | "This doesn't fit" — outlier cases, ledger/CDR anomalies | Isolation forest / graph anomaly |
| **Risk Assessment** | Repeat-offender / repeat-victim / area risk scoring | ML + rules, XAI-wrapped |
| **Policy Recommendation** | Aggregated, de-identified insights for command | Warehouse + fairness checks |

**Key design rule:** agents *cannot* fabricate. Every agent returns `(answer, evidence[], confidence)`. The Verifier rejects any answer whose claims lack backing evidence and forces a "I don't have enough grounded data" response instead of a hallucination.

---

## 5. Natural Language Engine

The engine turns one utterance into the right *combination* of retrieval strategies. Most systems pick one (usually NL→SQL). We route.

**Pipeline:**
```
Utterance → Language detect (kn/en/mixed) → Normalize/transliterate →
Intent + entity extraction → QUERY PLANNER (classify) →
  ├─ aggregate/statistical  → NL→SQL      (warehouse)
  ├─ relationship/multi-hop → NL→Cypher   (graph)
  ├─ "similar/meaning/find" → NL→Vector   (semantic)
  └─ mixed                  → HYBRID plan  (SQL to get IDs → graph expand → vector rank)
→ Execute → Fuse results → Reasoning/verify → Compose answer (+ citations) → (TTS if voice)
```

- **NL→SQL:** schema-constrained decoding + few-shot on the crime warehouse; validated against schema before execution (reject invalid columns).
- **NL→Graph (Cypher):** for traversals ("2 hops from this accused via shared phone"). LLM emits a *parameterized* Cypher template from a whitelisted library — never free-form execution on production graph.
- **NL→Vector:** embed the query, ANN search over FIR/MO/embedding space for "similar cases/offenders."
- **Hybrid retrieval:** the winning move — SQL filters the candidate set fast, graph expands relationships, vector ranks by semantic similarity. Results fused with reciprocal-rank fusion.
- **Conversational memory:** per-session working memory (entities in focus, "this bike," "that accused") + long-term case memory so an investigator resumes a thread days later.
- **Multi-turn reasoning:** the Planner keeps a scratchpad (ReAct-style) so follow-ups inherit context ("now show *their* vehicles").
- **Clarification:** if an entity is ambiguous (3 "Rajesh"), the system **asks** rather than guessing — it lists candidates with disambiguating attributes (age, station, FIR).
- **Context awareness:** honors the officer's jurisdiction and clearance — the same question returns different scope for a station SI vs a range IGP.

---

## 6. Knowledge Graph — the heart of the system

**Why a graph beats a relational DB here (concretely):**
- **Multi-hop is native.** "Accused → shares phone → Person → owns → Vehicle → seen at → Location → of → other FIR" is one traversal in Cypher; in SQL it's 5+ self-joins that get exponentially slow and unreadable.
- **Schema-flexible.** New relationship types (e.g., a new fraud modus) are new edges, not schema migrations across 1100 stations.
- **Link discovery is the query.** Finding that two "unrelated" cases share an address is a graph pattern match, not an analyst's luck.
- **Centrality/community = crime intelligence.** Kingpins are high-centrality nodes; gangs are dense communities — these are one-line graph algorithms, impossible in SQL.

**Node types:** Crime/Case, FIR, Person, (roles: Accused, Victim, Witness, Complainant), Vehicle, Phone, Address, PoliceStation, Officer, Weapon, Organization/Gang, Evidence/SeizedItem, FinancialAccount, Transaction, GeoLocation, TimeWindow, Event.

**ER graph (illustrative):**
```
        (Officer)
            │ INVESTIGATES
            ▼
 (PoliceStation)──REGISTERED──►(FIR)──ABOUT──►(Crime/Case)
                                 │  │  │
              REPORTS_CRIME ◄────┘  │  └────► OCCURRED_AT ─►(GeoLocation)
                                    │                          ▲
        (Person)──ACCUSED_IN────────┤                          │ NEAR
            │  │  └──VICTIM_IN───────┤              OCCURRED_DURING
            │  │     WITNESS_IN──────┘                          ▼
            │  │                                          (TimeWindow)
            │  ├─USES──►(Phone)──CALLED──►(Phone)  [call graph, weighted+temporal]
            │  ├─OWNS──►(Vehicle)──SEEN_AT──►(GeoLocation)
            │  ├─LIVES_AT─►(Address)◄─LIVES_AT─(Person)  [co-residence link]
            │  ├─MEMBER_OF─►(Organization/Gang)
            │  ├─HOLDS──►(FinancialAccount)──TRANSFER──►(FinancialAccount)
            │  └─ASSOCIATE_OF──►(Person)   [social edge, weighted]
                                     
 (FIR)──SEIZED──►(Evidence)     (Crime)──USED_WEAPON──►(Weapon)
 (FIR)──HAS_MO──►(MO signature vector)   ← links to Vector DB
```
All edges carry **temporal properties** (`valid_from`, `valid_to`, `observed_at`) and **confidence/provenance** (which FIR asserted this link). Temporal edges are what enable "evolution replay" and time-window pattern queries.

---

## 7. Graph analytics

| Capability | Algorithm | What it tells the investigator |
|---|---|---|
| **Criminal network detection** | Connected components + edge-weight filtering | Which people/cases form one operational cluster |
| **Influence ranking** | Betweenness + eigenvector/PageRank centrality | The *coordinator* (broker between subgroups) vs the *figurehead* — betweenness finds the person whose removal fractures the network |
| **Gang detection** | Louvain / Leiden community detection | Cohesive groups with dense internal ties |
| **Community detection** | Leiden (better modularity than Louvain) | Sub-cliques within a large network |
| **Shortest criminal connection** | Weighted shortest path (Dijkstra/BFS) | "How is suspect A linked to known kingpin B, and through whom?" |
| **Hidden association discovery** | Link prediction (Adamic-Adar, node2vec + classifier) | Likely-but-unrecorded ties → new investigative leads |
| **Money flow** | Weighted DAG traversal + cycle detection | Layering/round-tripping in transaction subgraphs |
| **Call graph analysis** | Temporal motif detection on CDR graph | Bursts of coordination before/after an incident |
| **Vehicle movement** | Spatio-temporal path reconstruction | Co-location of a vehicle with crime scenes in time windows |
| **Temporal graph evolution** | Snapshot diffing + dynamic community tracking | How a network grew, who joined when, when it "went active" |

**Explainer for influence ranking:** we report *both* betweenness (control of information flow — the fixer) and PageRank (embeddedness — the respected core), because they identify different, equally important roles. Presenting only "degree" (most contacts) would mislead — the loudest node is rarely the most important.

---

## 8. Crime pattern discovery

| Pattern | Method | Explanation |
|---|---|---|
| **Serial offenders** | MO-embedding clustering (vector) + linkage over unsolved FIRs | Same behavioral signature across cases with different/unknown accused → likely one offender |
| **Repeat crimes** | Entity-resolved offender history + recidivism sequence mining | Same person, repeated offense types |
| **Emerging clusters** | Spatio-temporal DBSCAN (ST-DBSCAN) on recent FIRs | New dense pocket forming that isn't yet a "known" hotspot |
| **Seasonal crimes** | STL time-series decomposition | Separates trend from recurring seasonal component |
| **Festival spikes** | Calendar-aware anomaly detection vs seasonal baseline | Flags Dasara/Deepavali burglary/pickpocketing surges *above* expected |
| **Cyber fraud waves** | Text-topic drift + phone/account graph bursts | New scam scripts spreading (detected as new MO topic + linked accounts) |
| **Location correlations** | Co-location lift / spatial association rules | Crime types that cluster at the same places |
| **Victim similarities** | Victim-attribute embedding clustering | Repeat-victimization risk profiles |
| **Behavior similarities** | MO signature nearest-neighbor | "Cases behaviorally like this one" |

**Why embeddings for MO:** an MO written as "entered through rear window, disabled CCTV, took only gold" is *semantically* matched to a differently-worded but identical MO. Keyword/SQL cannot; embeddings can. Serial-offender linkage is the flagship pattern demo.

---

## 9. Behavioral intelligence — criminology, not vibes

We *encode* criminological theory as features and explanation templates, so profiles are theory-grounded and defensible, not black-box guesses.

| Theory | How we operationalize it |
|---|---|
| **Routine Activity Theory** | Score locations/times by convergence of *motivated offender × suitable target × absence of guardian* (patrol coverage as guardian proxy). Drives hotspot & patrol features. |
| **Crime Pattern Theory** | Model offender *activity nodes/paths* (home, work, hangout) and *awareness space*; predicted offense area = intersection of awareness space and target-rich zones. |
| **Rational Choice Theory** | Feature the effort/reward/risk of targets → predict which target type an offender escalates to. |
| **Social Disorganization Theory** | Correlate area crime with socio-economic indicators (density, transience, amenities) at ward level for *area-level* risk (never individual). |
| **Broken Windows** | Track low-level-disorder signals as leading indicators of escalation in a zone. |
| **Behavioral profiling** | MO signature vector + escalation trajectory (property → violent?). |
| **Victimology** | Repeat-victimization scoring, target-hardening recommendations. |
| **Offender evolution** | Temporal sequence model over an individual's offense history. |

**Ethics guardrail:** individual-level "risk" is only ever presented as *investigative prioritization with evidence*, never as pre-crime guilt. Area-level socio-economic use is de-identified and aggregate. Bias flags (below) run on every profile.

---

## 10. Predictive AI

| Prediction | Model | Why this model |
|---|---|---|
| **Crime hotspots (space-time)** | ST-GNN (graph = spatial grid, temporal = recent counts) or ConvLSTM baseline | Captures spatial spillover *and* temporal momentum jointly |
| **Crime probability by cell/time** | Gradient-boosted trees (XGBoost/LightGBM) on engineered features | Strong tabular baseline, fast, and **feature-attributable (SHAP)** for XAI |
| **Emerging gangs** | Dynamic community detection + growth-rate anomaly | A community whose density/edges spike is an emerging organized group |
| **Repeat offenders** | Survival analysis / sequence model on offense history | Models *time-to-next-offense*, not just yes/no |
| **Repeat victimization** | Classifier on victim + incident features | Near-repeat theory: recently victimized targets are highest-risk short-term |
| **High-risk areas / times** | Kernel density + temporal decay | Interpretable, well-validated baseline |
| **Early-warning alerts** | Ensemble threshold + change-point detection | Fires when multiple weak signals co-occur |

**Model discipline:** every predictive model ships with (a) a **backtest** on held-out time periods (predict-then-observe), (b) SHAP/feature attributions surfaced to the officer, (c) a **fairness audit** across region/community to catch feedback-loop bias (over-policing → more data → more prediction there). We explicitly **do not** predict individual future criminality as a standalone claim — only *prioritize where evidence already points*, with the evidence shown.

---

*(Continued in Part 2: Geospatial, Explainable AI, Voice, Security, Dashboard, Reports, Tech Stack, Innovation, Metrics, Hackathon Strategy, and all output artifacts.)*
