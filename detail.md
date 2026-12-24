# SupplyChainIQ: Fleet & Raw Material Intelligence
**Prototype blueprint** · v1.0 · Data as-of 2026-12-23 · Seed 42

> **Data warning.** Only the material–supplier mapping is real. All prices, orders, stock, vehicles, delays and scores are fictional and must never be presented as KOHLER performance.

## Contents
1. Review of the original brief · 2. Goals and scope · 3. Business requirements · 4. Data · 5. System architecture · 6. High-level design · 7. Low-level design · 8. Database · 9. ML models · 10. Optimization · 11. Digital twin · 12. Conversational AI · 13. Explainability · 14. API · 15. Frontend · 16. Technology stack · 17. Security · 18. Testing and monitoring · 19. Execution plan · 20. Risks and open questions · Appendix: data dictionary

---
## 1. Review of the original brief
The brief is strong on data provenance, deterministic calculation and incremental delivery. These are the flaws and the fixes.

| # | Flaw | Why it matters | Fix in this plan |
|---|---|---|---|
| 1 | Assumes real supplier choice exists | 103 of 112 materials (92%) list one supplier, so ranking and multi-sourcing have almost nothing to choose between | Lead with **dependency risk**. Use TOPSIS only where there are 2+ options. Keep fictional candidates in a separate, labelled folder |
| 2 | Treats IDs as distinct entities | Some supplier and material names look like duplicates | Data-quality flag table; a human confirms; master is never edited |
| 3 | ML on synthetic data treated as model building | A model only rediscovers the generator's rules, and SHAP then explains the generator | Call it **pipeline verification**. Compare with baselines and hidden ground truth; claim no accuracy |
| 4 | 6 modules, 3 innovations and 15 documents before code | Likely to end with no working demo | One MVP vertical slice with acceptance gates; this file replaces the 15 documents |
| 5 | Seven LangGraph agents on a local 9B model | Slow, hard to debug, more tool errors | One tool-calling assistant; a fixed workflow graph later |
| 6 | `POST /ai/tools/execute` endpoint | Lets a client run internal tools directly | Removed. Tools run in-process behind an allow-list |
| 7 | Fleet assumed to be KOHLER's | Inbound material may be supplier-delivered or contracted; imports travel by sea | Add `incoterm` and `transport_arranged_by`; optimize only company-arranged road legs |
| 8 | Route optimization (VRP) assumed central | Inbound flow is mostly point-to-point into one plant | Consolidation and vehicle choice first; VRP only for multi-pickup "milk runs" |
| 9 | Reorder formula ignores demand variability; procurement netting can double-count safety stock | Wrong quantities | Full formula and inventory position in §10 |
| 10 | Delivery, lead-time and fulfilment criteria overlap | The same behaviour is weighted twice | Five criteria with defined formulas (§9) |
| 11 | CatBoost supplier-risk classifier | 49 suppliers and no real labels | Transparent rule and score bands |
| 12 | Authentication deferred | Supplier names are commercially sensitive | Local-only, simple login, private repository from day 1 |
| 13 | Public routing service implied | Sends supplier and plant locations to a third party | Haversine estimate now; self-hosted OSRM later |
| 14 | No units, currency, goods receipts, quality inspections, BOM or transporters | Calculations cannot be made consistent | kg and INR; receipts, inspections and BOM added. Transporter master is a later addition |
| 15 | No rule for provenance of *derived* values | Real mapping plus fake stock could look real | Any output touching a SYNTHETIC input is labelled SYNTHETIC |
| 16 | No targets, team or timeline | "Done" is undefined | §2 and §19 |

## 2. Goals and scope
**One-line goal:** show, on a laptop, that a planner can ask "what will run short, why, and what can I do?" and get a traceable answer.

| Release | Contents |
|---|---|
| **MVP (weeks 1–6)** | Ingestion, dependency analysis, supplier score, demand forecast, reorder recommendation, alerts, chat with 6 tools, 4 screens |
| **V2 (weeks 7–10)** | ETA/delay model, fleet utilization, consolidation, scenario simulator |
| **V3 (weeks 11–12+)** | Allocation optimizer, milk-run VRP, agent workflow, maps |

**Out of scope:** writing to ERP, automatic ordering, live GPS, outbound distribution, production use.

**Demo acceptance targets**
- Every number in a chat answer matches the API result.
- At least 90% correct tool selection on a 60-question test set.
- Forecast beats seasonal naive on WAPE for regular-demand materials, or the baseline is used.
- Every recommendation shows its inputs, rule or objective, and data source.

## 3. Business requirements
**Users:** procurement planner (primary), logistics coordinator, supply-chain manager, administrator.

| ID | Requirement | Release |
|---|---|---|
| BR-01 | List materials, suppliers and single-source dependencies | MVP |
| BR-02 | Score suppliers with visible criteria and editable weights | MVP |
| BR-03 | Forecast weekly demand 13 weeks ahead with intervals | MVP |
| BR-04 | Flag shortage risk and recommend a quantity and order date | MVP |
| BR-05 | Raise alerts with evidence and an acknowledge action | MVP |
| BR-06 | Answer natural-language questions through tools | MVP |
| BR-07 | Predict arrival date and delay probability for shipments | V2 |
| BR-08 | Report utilization, empty running and cost per tonne-km | V2 |
| BR-09 | Compare baseline and what-if scenarios | V2 |
| BR-10 | Propose feasible sourcing and vehicle allocations for approval | V3 |

**Non-functional:** runs offline on one machine; dashboard API under 2 s; chat begins streaming within about 10 s (measure on your hardware); all runs reproducible from a seed; every consequential action needs human approval.

## 4. Data
### 4.1 The real dataset
`India_ZRAW_Material_Supplier_Master.xlsx`: 121 rows, 112 materials, 49 suppliers, no missing values, no duplicate pairs.

**Findings from it (real):**
- 103 materials have one listed supplier; 9 have two.
- Supplier 193269 (TORRECID) is linked to 15 materials and 213931 (CERADECOR) to 14, together 26% of materials.
- Items to confirm (`data/master/data_quality_flags.csv`): possible same-company IDs (two Shanti Chemical Works, two SNF, two Vibrantz Thailand), repeated descriptions under different IDs, and likely typos (`RIT VFI-5140`, `BRIDHT RED STAIN`, `BENTONITE POWER`). If the Shanti and SNF pairs are each one company, two more materials are effectively single-source.
- A single listed supplier is a **master-data dependency**. It does not prove that no other source exists.

### 4.2 Provenance
| Value | Meaning |
|---|---|
| `REAL_MASTER` | Copied from the workbook |
| `SYNTHETIC` | Generated or inferred, including category, country, incoterm |
| `APPROVED_OPERATIONAL` | Reserved for future KOHLER data |

Folders: `data/master` (real, plus review flags), `data/synthetic`, `data/simulation_entities` (20 fictional candidate suppliers, IDs ≥ 900001, never in transactions), `data/ground_truth` (hidden generator parameters, **never a model input**).

### 4.3 How the synthetic data is built
`scripts/generate_synthetic_data.py` runs a day-by-day simulation from 2024-01-01 to 2026-12-23:

`production calendar → consumption → stock → weekly reorder → purchase order → supplier dispatch → transit → receipt → inspection → stock`

| Area | Assumption (all fictional) |
|---|---|
| Plant | Destination assumed to be the Jhagadia, Gujarat plant |
| Demand | Monthly seasonality, 0.4% monthly growth, low Sundays, gamma noise; most stains are intermittent |
| BOM | Six product families; kg per piece is consistent with demand only on average |
| Category | Inferred from description keywords; **have a domain expert check it** |
| Country | Inferred from supplier name; Indian cities and coordinates are random (Bikaner-named firms placed in Bikaner) |
| Imports | 35–59 day nominal lead time; only the port→plant road leg is modelled |
| Domestic | Lead time from distance plus handling |
| Delays | Hidden supplier reliability, traffic, rainfall, port congestion, outages |
| Inventory policy | Weekly review, safety stock at z=1.65, order-up-to, MOQ, lot and monthly capacity limits |
| Fleet | 12 owned and 36 contracted trucks of 10–32 t; loads under 3 t are supplier-delivered |
| Disruptions | Planted outages, monsoons, port congestion, an 18% demand surge (Sep–Oct 2026), and a live TORRECID outage from 2026-12-10 |

### 4.4 What the generated data looks like (seed 42, fictional)
| Measure | Value |
|---|---|
| Purchase order lines / shipments / trips | 3,904 / 3,865 / 3,040 |
| Demand fill rate | 99.5% |
| Receipts on or before promised date | 72.5% |
| Mean truck utilization | 85% |
| Empty share of company trip km | 46% |
| Open PO lines (overdue) | 51 (15) |
| Materials under 10 days of stock cover | 29 |

`scripts/validate_data.py` runs 22 integrity checks (real pairs only, chronology, capacity, MOQ, stock ledger, no overlapping trips, unchanged source file). All pass for seed 42.

### 4.5 Known limits of this data
- No partial or split deliveries, cancellations, price breaks or returns workflow.
- No GPS, hourly timestamps or road routing; ETA is in whole days.
- Supplier-delivered freight is assumed to be inside the unit price.
- 11 shipments are marked `SPOT_MARKET` (no truck free); part of their load may appear on a company trip.
- Demand is generated, so seasonality found by a model is the seasonality that was put in.

### 4.6 Replacing synthetic data with real data
1. Treat the CSV columns (Appendix) as the **data contract**.
2. Replace one domain at a time in this order: purchase orders and receipts → inventory and consumption → production plan and BOM → quality → transport.
3. Map ERP fields through a config file per source, not in business code.
4. Load into a separate database schema with `data_source=APPROVED_OPERATIONAL`; never mix rows in one scenario.
5. Profile, reconcile the stock ledger, then retrain and revalidate every model from scratch.

## 5. System architecture
```mermaid
flowchart TB
  X[Real Excel master] --> I[Ingestion and validation]
  G[Synthetic generator] --> I
  F[Future ERP, CSV, API] -.-> I
  I --> DB[(PostgreSQL)]
  DB --> S[Domain services: suppliers, inventory, forecasting, delivery, fleet, alerts]
  S --> O[Optimization and simulation]
  J[Scheduled jobs: forecast, score, alert] --> S
  S --> API[FastAPI]
  O --> API
  API --> UI[React control tower]
  UI --> A[Assistant service]
  A <--> L[Ollama: qwen3.5:9b]
  A --> T[Allow-listed read-only tools]
  T --> S
```
The architecture is a **modular monolith**: one backend process, one database, and Ollama on the host.

## 6. High-level design
| Layer | Responsibility | Rule |
|---|---|---|
| Ingestion | Read, validate, map, stamp provenance | Rejects bad rows with a report |
| Database | System of record | Constraints enforced here as well as in code |
| Domain services | All calculations | Pure Python, unit tested, no LLM |
| Decision engine | Optimization and scenarios | Returns options, never executes them |
| Assistant | Intent, tool calls, wording | Cannot write operational tables |
| API | Validation, auth, pagination | Same services for UI and assistant |
| UI | Present and approve | Always shows data-source badge |

**Recommendation life cycle:** `DRAFT → PROPOSED → APPROVED | REJECTED → EXPIRED`, with user, time and input snapshot.

**Question flow**
```mermaid
sequenceDiagram
  User->>API: "Will we run short of zircon?"
  API->>LLM: question + tool schemas
  LLM->>API: find_material("zircon")
  API->>LLM: matching IDs
  LLM->>API: get_inventory_status(id)
  API->>LLM: verified JSON with data_source
  LLM->>API: explanation
  API->>API: check numbers against tool JSON
  API->>User: streamed answer + evidence links
```

## 7. Low-level design
```text
supplychain-iq/
  backend/app/
    main.py
    core/            config.py, security.py, logging.py
    db/              session.py, models.py, migrations/
    ingestion/       excel.py, csv_loader.py, contracts.py
    modules/<name>/  router.py, schemas.py, service.py, repository.py
                     (suppliers, inventory, forecasting, delivery, fleet, alerts, simulation)
    assistant/       client.py, router.py, tools.py, guard.py, prompts/
  backend/ml/        features.py, forecast.py, eta.py, registry.py
  backend/tests/
  frontend/src/      pages/, components/, api/, types/
  data/  scripts/  docker-compose.yml  .env.example
```
Create a folder only when its first feature is built.

### 7.1 Service interfaces
| Function | Returns |
|---|---|
| `dependency_report()` | material, supplier count, concentration, flags |
| `score_suppliers(material_id, weights, window_days)` | criterion values, weighted score, confidence |
| `forecast(material_id, horizon_weeks)` | p10, p50, p90, model, backtest WAPE |
| `inventory_status(material_id)` | on hand, reserved, open orders, cover, ROP, stockout date |
| `recommend_order(material_id)` | quantity, supplier split, latest order date, constraints hit |
| `predict_delivery(shipment_id)` | expected date, delay probability, factors |
| `run_scenario(spec)` | baseline and scenario KPIs, assumptions |

Every response carries `data_source`, `as_of`, `inputs_used` and `warnings`.

### 7.2 Alert rules (start with rules, not models)
| Alert | Trigger | Severity |
|---|---|---|
| Shortage | Projected stock < 0 before earliest replenishment | Critical |
| Low cover | Inventory position ≤ ROP | High |
| Overdue PO | Open line past promised date | High if cover < lead time, else Medium |
| Demand anomaly | 4-week actual differs from forecast by > 3 robust deviations | Medium |
| Capacity | Required quantity > remaining monthly capacity | High |
| Dependency | Single-source and supplier disruption active | Critical |

Deduplicate on `(type, material, supplier, shipment)`; status is `OPEN → ACKNOWLEDGED → RESOLVED`.

## 8. Database
```mermaid
erDiagram
  MATERIALS ||--o{ MATERIAL_SUPPLIERS : has
  SUPPLIERS ||--o{ MATERIAL_SUPPLIERS : provides
  MATERIAL_SUPPLIERS ||--o{ PURCHASE_ORDER_LINES : constrains
  PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_LINES : contains
  PURCHASE_ORDER_LINES ||--o{ SHIPMENTS : ships
  SHIPMENTS ||--o{ GOODS_RECEIPTS : received
  GOODS_RECEIPTS ||--|| QUALITY_INSPECTIONS : inspected
  SHIPMENTS ||--o{ TRIP_SHIPMENTS : loaded
  VEHICLE_TRIPS ||--|{ TRIP_SHIPMENTS : carries
  VEHICLES ||--o{ VEHICLE_TRIPS : makes
  MATERIALS ||--o{ INVENTORY_TRANSACTIONS : moves
  MATERIALS ||--o{ DEMAND_FORECASTS : forecast
  PRODUCTS ||--o{ BILL_OF_MATERIALS : uses
  MATERIALS ||--o{ BILL_OF_MATERIALS : in
```
**Application tables added at build time:** `model_runs`, `demand_forecasts`, `supplier_scores`, `delivery_predictions`, `alerts`, `recommendations`, `simulation_runs`, `users`, `chat_sessions`, `chat_messages`, `tool_logs`.

```sql
CREATE TABLE material_suppliers (
  material_id BIGINT REFERENCES materials,
  supplier_id BIGINT REFERENCES suppliers,
  data_source TEXT NOT NULL CHECK (data_source IN ('REAL_MASTER','SYNTHETIC','APPROVED_OPERATIONAL')),
  PRIMARY KEY (material_id, supplier_id)
);
CREATE TABLE purchase_order_lines (
  po_line_id TEXT PRIMARY KEY,
  po_id TEXT NOT NULL REFERENCES purchase_orders,
  material_id BIGINT NOT NULL,
  supplier_id BIGINT NOT NULL,
  ordered_qty_kg NUMERIC NOT NULL CHECK (ordered_qty_kg > 0),
  unit_price_inr NUMERIC NOT NULL CHECK (unit_price_inr >= 0),
  promised_date DATE NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('OPEN','RECEIVED','CANCELLED')),
  data_source TEXT NOT NULL,
  FOREIGN KEY (material_id, supplier_id) REFERENCES material_suppliers
);
```
Index `(material_id, date)` on consumption and inventory, `(supplier_id, order_date)` on orders, and `(status, planned_arrival_date)` on shipments.

## 9. ML models
### 9.1 Supplier score (no ML)
| Criterion | Weight | Definition over trailing 365 days | Score 0–100 |
|---|---|---|---|
| Delivery | 0.30 | share received by promised date | share × 100 |
| Quality | 0.25 | 1 − rejected/received | linear, 95% → 0, 100% → 100 |
| Price | 0.25 | current price vs median for that material | 100 at ≤90% of median, 0 at ≥120% |
| Lead-time consistency | 0.10 | standard deviation of days late | 100 at 0, 0 at 14+ |
| Capacity headroom | 0.10 | spare / required monthly quantity | capped at 100 |

Fixed scales let single-source suppliers be scored too. With under 10 receipts, show **Insufficient evidence**. For single-source materials price has no peer: drop it and re-normalize the weights. Show a ±20% weight sensitivity check. Use TOPSIS only for 2+ options. Risk band = score plus dependency: a good score on a single-source item is still a dependency risk.

### 9.2 Demand forecasting
- Grain: weekly; horizon 13 weeks, which covers the longest lead time.
- Classify by ADI and CV²: smooth/erratic use seasonal naive, moving average, ETS, then LightGBM; intermittent/lumpy use Croston, SBA, TSB.
- Validation: rolling origin, at least 6 folds. Metrics: WAPE, MAE, RMSE, bias = Σ(forecast − actual)/Σactual.
- Intervals: empirical residual quantiles per horizon.
- With real data, stockout periods hide demand: use `demand`, not `issued`, or correct for censoring.
- Skip SARIMA and deep learning unless baselines clearly fail.

### 9.3 ETA and delay
- Two questions: **at order** (will it be late?) and **at dispatch** (when will it arrive?). Train separately.
- Targets: days late against promise; transit days.
- Features known at that moment only: supplier's past on-time rate, distance, month, quantity, incoterm, traffic/rain outlook, open-order load.
- Baseline: supplier historical median. Model: LightGBM (classifier plus quantile regressor).
- Split by time. Never use actual arrival, future weather or `ground_truth/`.
- Metrics: MAE in days, PR-AUC, Brier score and a calibration plot.

### 9.4 Anomalies
Robust z-score first. Add Isolation Forest only if planted disruptions are detected better than with rules (precision and recall against `disruption_events.csv`, which the detector must not read).

### 9.5 Model registry
Record name, version, data hash, seed, features, parameters, metrics, provenance and artifact path. A JSON registry is enough until experiments justify MLflow.

## 10. Optimization and inventory maths
**Safety stock** (protection period = lead time L plus review period R):

SS = z · √((L+R)·σ_d² + d̄²·σ_L²)  and  ROP = d̄·(L+R) + SS

**Inventory position** = on hand + open orders − reserved − backorders. Open orders that will miss the need date are excluded from the near-term projection.

**Order quantity** = max(0, S − position), rounded up to the lot size; at least MOQ if positive; at most remaining capacity. Report any uncovered quantity.

### 10.1 Supplier allocation (MILP)
Variables: q[s,t] ≥ 0 quantity, y[s,t] ∈ {0,1} order placed, short[t] ≥ 0, I[t] ≥ 0.

Minimize Σ(price·q + freight·q + fixed·y) + Σ(holding·I[t] + penalty·short[t]) + Σ(risk_cost[s]·q)

Subject to:
- I[t] = I[t−1] + receipts[t] + Σ q[s, t−L_s] − d[t] + short[t]
- MOQ_s·y ≤ q ≤ Cap_s·y
- q in multiples of the lot size
- quality score ≥ threshold, qualified pairs only
- budget limit

All terms are in INR; penalty and risk costs are business assumptions to approve. If infeasible, return the binding constraint. Offer three plans: lowest cost, lowest risk, balanced. Solver: OR-Tools.

### 10.2 Vehicle assignment and consolidation
x[i,v] = shipment i on vehicle v, u[v] = vehicle used. Minimize Σ cost_v·u[v] subject to each shipment assigned once, Σ weight_i·x[i,v] ≤ capacity_v·u[v], vehicle availability, compatible materials (bagged and bulk not mixed without approval) and delivery deadline.

### 10.3 Milk runs (V3)
Capacitated VRP with time windows over domestic pickup points in one cluster, ending at the plant. Start with a self-hosted road distance matrix when available. Compare with direct trips; an infeasible road or time window rejects a shorter route.

## 11. Digital twin and scenarios
Refactor the generator's daily loop into an engine that accepts a starting state and a scenario. SimPy is optional because the daily step is sufficient.

```yaml
scenario: torrecid_outage_extended
horizon_days: 90
runs: 100
changes:
  - {type: supplier_outage, supplier_id: 193269, days: 45}
  - {type: demand_multiplier, category: STAIN, value: 1.2}
```
Run baseline and scenario with **the same random seeds**. Report median and p10–p90 for shortage kg, stockout days, procurement cost, on-time rate and truck use. Label every result as a simulation estimate.

Scenarios: 7-day supplier failure, +20% demand, +15% transport cost, vehicle loss, shipment delay, alternative (SIM) supplier.

## 12. Conversational AI
**Model:** `qwen3.5:9b` through the Ollama API. The library build is about 6.6 GB and lists tool and thinking support. At least one user has reported tool calls printed as text on certain Ollama versions, so run your tool tests before upgrading and keep a working version pinned.

| Setting | Starting value |
|---|---|
| `think` | false for routing and summaries |
| `temperature` | 0.1 (the model default is 1) |
| `presence_penalty` | 0 (the model default is 1.5) |
| `num_ctx` | 8192; raise only if needed |
| Tool rounds | maximum 4 |

Model name, host and these values live in `.env`. About 16 GB of RAM or a suitable GPU is a sensible starting point; measure speed on your PC.

| Tool | Input | Release |
|---|---|---|
| `find_material` / `find_supplier` | text | MVP |
| `get_material_suppliers` | material_id | MVP |
| `get_dependency_report` | limit | MVP |
| `get_supplier_profile` | supplier_id | MVP |
| `get_inventory_status` | material_id | MVP |
| `get_alerts` | severity, limit | MVP |
| `forecast_demand`, `recommend_order`, `compare_suppliers` | IDs, horizon | after MVP core |
| `predict_delivery`, `get_fleet_utilization`, `run_scenario` | IDs, spec | V2 |

```python
class InventoryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    material_id: int = Field(ge=1)
```

**Guardrails**
- Validate arguments with Pydantic; allow one repair attempt.
- Tools are parameterized read-only queries on a read-only database role. No generated SQL.
- Resolve names to IDs; ask when several match (several materials share a description).
- Compare numbers in the answer with tool JSON; if one is unsupported, show a templated answer.
- Append the data-source notice in code, not by trusting the model.
- Treat text from data or documents as data, never as instructions.
- Keep context per session; summarize old turns.

**System prompt (starting point)**
```text
You are a supply chain assistant. Use tools for every fact and number.
Never estimate, calculate or invent values. If a tool cannot answer, say what is missing.
State single-source findings as "listed in the master data".
Say when results rest on synthetic data. You cannot place orders or change records.
```

**Evaluation:** 60 questions (lookup, comparison, ambiguous name, unsupported, adversarial, follow-up) scored on tool choice, arguments, numeric match and refusal behaviour.

**Agents (V3):** a fixed LangGraph pipeline (demand → inventory → supplier → logistics → risk → summary) over the same services, with a human approval step. These are workflow nodes, not free-running agents.

## 13. Explainability
| Output | Explanation shown |
|---|---|
| Supplier score | criterion values, weights, sample size, sensitivity |
| Forecast | history, trend and season parts, model, backtest error |
| Reorder | stock, open orders, demand, lead time, safety stock, formula |
| Delay model | top SHAP factors, worded as associations, not causes |
| Alert | rule, threshold, observed value |
| Optimization | before and after, cost parts, binding constraints, alternatives |
| Scenario | changed parameters, assumptions, range of outcomes |

The model receives these as structured facts and only rewords them.

## 14. API
Base `/api/v1`; JSON; `?limit=&offset=`; errors as `{code, message, details}`.

| Method and path | Purpose |
|---|---|
| `POST /auth/login` | Sign in |
| `GET /materials`, `/materials/{id}`, `/materials/{id}/suppliers` | Master data |
| `GET /suppliers`, `/suppliers/{id}` | Master data and profile |
| `GET /suppliers/rankings?material_id=` | Scores |
| `POST /suppliers/compare` | Side by side |
| `GET /dependencies` | Single-source report |
| `GET /forecast/materials/{id}` · `POST /forecast/runs` | Forecasts |
| `GET /inventory/{id}` · `POST /inventory/recommendations` | Stock and order advice |
| `GET /shipments` · `POST /delivery/predictions` | Tracking and ETA |
| `GET /fleet/utilization` · `POST /fleet/allocations` | Fleet |
| `POST /routes/optimize` | Milk runs |
| `GET /alerts` · `POST /alerts/{id}/acknowledge` | Alerts |
| `POST /simulations` · `GET /simulations/{id}` | Scenarios |
| `POST /recommendations/{id}/decision` | Approve or reject |
| `POST /ai/chat` (server-sent events) · `GET /ai/sessions/{id}` | Assistant |

Declare `/suppliers/rankings` before `/suppliers/{id}` in FastAPI.

```json
{"material_id": 1188575, "on_hand_kg": 0, "days_of_cover": 0,
 "data_source": "SYNTHETIC", "as_of": "2026-12-23", "warnings": []}
```
(Shape example only; values are placeholders.)

## 15. Frontend
| Page | Main components | Release |
|---|---|---|
| Overview | KPI cards, top alerts, shortage list | MVP |
| Suppliers | table, score breakdown, weight sliders, dependency view | MVP |
| Material & inventory | stock projection, forecast band, order advice | MVP |
| Assistant | streamed chat, tool indicators, evidence links, suggested questions | MVP |
| Shipments & fleet | timeline, delay risk, utilization | V2 |
| Scenarios | parameter form, baseline vs scenario | V2 |
| Routes | Leaflet map | V3 |
| Data & models | provenance, quality flags, model runs | V2 |

Shared: data-source badge on every card, as-of date, loading, empty and error states. Dark navy with teal accents; status uses text and icon as well as colour.

## 16. Technology stack
| Area | MVP choice | Add later |
|---|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic | |
| Data | PostgreSQL, pandas, NumPy | Polars |
| ML | statsmodels, scikit-learn, LightGBM | SHAP (V2); CatBoost or XGBoost only if compared |
| Optimization | OR-Tools | Pyomo if needed |
| Simulation | own daily engine, NetworkX | SimPy |
| AI | Ollama, `qwen3.5:9b`, direct tool loop | LangGraph (V3), embeddings and pgvector for documents |
| Frontend | React, TypeScript, Vite, Tailwind, shadcn/ui, TanStack Query, Recharts | Leaflet |
| Jobs | scripts or APScheduler | |
| Quality | pytest, HTTPX, Playwright, Git, Docker Compose | |

Lock dependency versions when the project is first set up. Faker and SciPy are not needed by the current generator.

## 17. Security
- Keep the repository private; do not commit the real workbook or master CSVs to a public host.
- Get KOHLER approval before using real names in any demo or external tool.
- Bind services to localhost; hashed passwords; roles `viewer`, `planner`, `admin`.
- Secrets in `.env`; read-only database role for the assistant; log tool calls and approvals.

## 18. Testing and monitoring
| Area | Tests |
|---|---|
| Data | `validate_data.py` on every regeneration |
| Services | unit tests for formulas, MOQ, capacity, zero demand, no history |
| ML | time-split check, leakage test, baseline comparison |
| Optimization | constraint checks on every solution; infeasible cases |
| Assistant | 60-question set |
| End to end | shortage → recommendation → approval in Playwright |

Monitor forecast WAPE and bias, delay calibration, missing inputs, feature drift, tool failure rate and response time.

## 19. Execution plan
Assumes one developer working full time; scale if part time.

| Week | Work | Done when |
|---|---|---|
| 1 | Repo, Compose, schema, load CSVs | 22 checks pass; row counts match manifest |
| 2 | Master APIs, dependency report, supplier score | Score traceable to receipts |
| 3 | Weekly series, baselines, backtest | Model chosen per demand class |
| 4 | Inventory projection, reorder, alerts | TORRECID outage appears with affected materials |
| 5 | Ollama tool loop, guard, test set | Targets in §2 met |
| 6 | Four UI pages, demo script | **MVP demo** |
| 7–8 | ETA/delay model, shipment and fleet pages | Beats supplier-median baseline or is not used |
| 9–10 | Scenario engine, consolidation | Baseline vs scenario reproducible |
| 11–12 | Allocation MILP, hardening, docs; milk runs and agent graph if time | **Final demo** |

**Demo story:** overview shows alerts → open a TORRECID colour material → see outage, stock cover and overdue orders → ask the assistant why → compare a clearly labelled SIM candidate → run the outage scenario → approve a proposed action.

**Start now**
```bash
pip install pandas numpy openpyxl
python scripts/generate_synthetic_data.py --seed 42
python scripts/validate_data.py
ollama pull qwen3.5:9b
```

## 20. Risks and open questions
| Risk | Mitigation |
|---|---|
| Synthetic results mistaken as real | Badges, notices in code, demo disclaimer |
| Scope creep | Release gates in §2 |
| Weak tool calling or slow model | Few tools, thinking off, templated fallback |
| Wrong inferred category or country | Domain review before demo |
| Real data differs in shape | Data contract plus mapping layer |

**Questions for KOHLER**
1. Is Jhagadia the receiving plant for these materials?
2. Who arranges inbound transport, and on which incoterms?
3. Are the flagged duplicate IDs really the same entity?
4. Are there qualified alternates that are not in this master?
5. Which ERP tables and how much history can be shared?
6. What service level, budget limits and approval steps apply?

---
## Appendix: data dictionary
Units: `_kg` kilograms, `_inr` Indian rupees, `_km` kilometres, `_days` calendar days, `_pct` percent. Blank actual dates mean the event had not happened at the as-of date.

| File (under `data/`) | Rows | Grain | Key | Columns |
|---|---|---|---|---|
| `ground_truth/supplier_latent.csv` | 49 | hidden generator truth, evaluation only | supplier_id | supplier_id, latent_on_time_probability, latent_lot_pass_probability |
| `master/data_quality_flags.csv` | 10 | one item to review | - | flag_type, ids, values |
| `master/material_suppliers.csv` | 121 | one listed pair | material_id+supplier_id | material_id, supplier_id |
| `master/materials.csv` | 112 | one material | material_id | material_id, material_description |
| `master/suppliers.csv` | 49 | one supplier | supplier_id | supplier_id, supplier_name |
| `simulation_entities/sim_material_suppliers.csv` | 80 | FICTIONAL candidate quote | material_id+supplier_id | material_id, supplier_id, quoted_price_inr, lead_time_days, monthly_capacity_kg, sample_quality_score, qualification_status |
| `simulation_entities/sim_suppliers.csv` | 20 | FICTIONAL candidate supplier | supplier_id | supplier_id, supplier_name, entity_type, qualification_status |
| `synthetic/bill_of_materials.csv` | 672 | product x material | product_id+material_id | product_id, material_id, kg_per_piece |
| `synthetic/delivery_events.csv` | 7,718 | shipment event | shipment_id+event_type | shipment_id, event_date, event_type |
| `synthetic/disruption_events.csv` | 22 | planted event | event_id | event_id, event_type, start_date, end_date, supplier_id, port_id, magnitude, description |
| `synthetic/goods_receipts.csv` | 3,853 | receipt | grn_id | grn_id, shipment_id, po_line_id, material_id, receipt_date, received_qty_kg, accepted_qty_kg |
| `synthetic/inventory_current.csv` | 112 | stock at as-of date | material_id | material_id, as_of_date, on_hand_kg, reserved_kg, on_order_kg |
| `synthetic/inventory_monthly_snapshot.csv` | 4,032 | month end x material | date+material_id | snapshot_date, material_id, on_hand_kg, on_order_kg |
| `synthetic/inventory_transactions.csv` | 95,303 | stock movement | material_id+date+type+reference | txn_date, material_id, txn_type, qty_kg, balance_kg, reference_id |
| `synthetic/locations.csv` | 52 | plant, port or site | location_id | location_id, name, type, state, country, lat, lon |
| `synthetic/material_attributes.csv` | 112 | assumed material attributes | material_id | material_id, category_inferred, base_uom, std_cost_inr, shelf_life_days, demand_pattern_designed, service_level_target |
| `synthetic/material_consumption.csv` | 91,859 | day x material with demand | date+material_id | date, material_id, demand_qty_kg, issued_qty_kg, unmet_qty_kg |
| `synthetic/production_plan.csv` | 234 | month x product | month+product_id | month, product_id, planned_pieces |
| `synthetic/products.csv` | 6 | product family | product_id | product_id, product_family, fired_weight_kg |
| `synthetic/purchase_order_lines.csv` | 3,904 | PO line | po_line_id | po_line_id, po_id, material_id, supplier_id, ordered_qty_kg, unit_price_inr, promised_date, status |
| `synthetic/purchase_orders.csv` | 2,765 | PO header | po_id | po_id, supplier_id, order_date, currency |
| `synthetic/quality_inspections.csv` | 3,853 | inspection | inspection_id | inspection_id, grn_id, result, rejected_qty_kg, defect_type |
| `synthetic/routes.csv` | 49 | supplier origin to plant | route_id | route_id, origin_location_id, destination_location_id, supplier_id, est_road_km, est_drive_days, distance_method |
| `synthetic/shipments.csv` | 3,865 | shipment (one per dispatched line) | shipment_id | shipment_id, po_line_id, origin_location_id, destination_location_id, transport_arranged_by, qty_kg, dispatch_date, planned_arrival_date, actual_arrival_date, status |
| `synthetic/supplier_material_terms.csv` | 121 | commercial terms per pair | material_id+supplier_id | material_id, supplier_id, unit_price_inr, moq_kg, lot_size_kg, monthly_capacity_kg, lead_time_days, incoterm, allocation_share |
| `synthetic/supplier_performance_monthly.csv` | 1,580 | supplier x month, derived from receipts | supplier_id+month | supplier_id, month, receipts, on_time_receipts, avg_late_days, received_qty_kg, rejected_qty_kg |
| `synthetic/supplier_price_history.csv` | 1,452 | quarterly price | pair+effective_from | material_id, supplier_id, effective_from, unit_price_inr |
| `synthetic/supplier_profile.csv` | 49 | assumed supplier attributes | supplier_id | supplier_id, country_assumed, city_fictional, location_id, sourcing_type, entry_port_id, nominal_lead_time_days |
| `synthetic/trip_shipments.csv` | 3,270 | load on a trip | trip_id+shipment_id | trip_id, shipment_id, qty_kg |
| `synthetic/vehicle_trips.csv` | 3,040 | company-arranged trip | trip_id | trip_id, vehicle_id, origin_location_id, destination_location_id, dispatch_date, return_date, load_kg, capacity_kg, utilization_pct, loaded_km, empty_km, backhaul_flag, fuel_litres, fuel_cost_inr, toll_inr, driver_cost_inr, other_cost_inr, total_cost_inr |
| `synthetic/vehicles.csv` | 48 | truck | vehicle_id | vehicle_id, vehicle_type, capacity_kg, kmpl_loaded, ownership, home_location_id |
| `synthetic/weather_traffic_daily.csv` | 1,088 | day | date | date, region, rainfall_mm, traffic_index |
