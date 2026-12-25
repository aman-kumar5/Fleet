# KOHLER SupplyChainIQ — Project status and implementation plan

## Executive summary

SupplyChainIQ is a database-backed supply-chain intelligence prototype with 14 responsive frontend routes. It combines audited master data with explicitly synthetic operational records. The current release supports demonstrations and investigation workflows. Operational deployment still requires domain approval, live integrations and further validation.

This report covers work through Phase 6.1. The [roadmap](IMPLEMENTATION_ROADMAP.md), [design handoff](DESIGN_HANDOFF.md) and [frontend review](PHASE_6_FRONTEND_REVIEW.md) provide earlier implementation context.

## Work completed

| Phase | Delivered |
|---|---|
| 0–1 | Audited the frozen baseline, reviewed frontend routes, established shared visual tokens, responsive navigation, tables, evidence sheets and initial screens. |
| 2 | Added versioned PostgreSQL storage, migrations, historical and V2 ingestion, reconciliation and repeat-ingestion checks. |
| 3 | Connected database-backed API views and standardized evidence and dataset responses. |
| 4 | Implemented material, supplier, inventory, procurement and quality intelligence, statistical forecasts and constrained sourcing calculations. Unknown qualification remains explicit. |
| 5 | Added fleet, estimated routes, shipment timelines, disruption signals, isolated Digital Twin scenarios and validated local assistant tools. |
| 6 | Delivered the 14 responsive control-tower screens, shared design system, charts, filters, drill-downs and assistant evidence navigation. |
| 6.1 | Reviewed the three supplied Figma overview screenshots covering the 14 desktop frames. Added numbered desktop navigation, operational metric strips, horizontal supplier/material/fleet charts, a dashboard lane map, workflow metrics and clearer assistant explanations. Split page and chart loading and reduced map geometry resolution. |

## Visual review

The screenshots were viewed at approximately 27% zoom. They establish layout and hierarchy, but do not provide precise spacing, component states or mobile frames. The connected Figma file remains inaccessible to the integration. This review therefore uses the supplied images as visual references and does not establish pixel-level parity.

| Screen | Review outcome |
|---|---|
| Executive Dashboard | Added lane map and aligned headline metrics with listed materials, single sourcing, low cover and on-time receipts. The low-cover table now sits beside a 28-day material demand trend. |
| Supplier Intelligence | Added headline metrics and ranked on-time receipt bars. |
| Material Intelligence | Added headline metrics and inventory value by category. |
| Demand Forecasting | Added demand history and forecast status metrics. Existing evaluated forecast and model results remain available. |
| Inventory Management | Added stock and cover metrics. The existing distribution and demand-window controls remain. |
| Fleet Management | Added vehicle and trip metrics and horizontal utilization by class. |
| Route Optimization | Added lane metrics alongside the existing estimated map and assignment calculator. |
| Shipment Tracking | Added status and quantity metrics. Recorded timelines remain available; a dedicated shipment movement map is pending. |
| Disruption Monitoring | Added active, derived and low-cover metrics. Source and derived signals retain distinct labels. |
| Digital Twin | Added draft configuration and run-state metrics. Scenario execution remains isolated. |
| Conversational AI | Kept the conversation and evidence layout and clarified expandable calculation basis and source data. |
| Data and Model Monitoring | Added dataset, validation and model readiness metrics. |
| Procurement | Added order-line and quantity metrics and retained feasibility calculations. |
| Quality Intelligence | Added inspection quantity metrics and retained rejection trends and evidence. |

Local Playwright screenshots were captured for all routes at desktop, tablet and mobile widths. Dedicated Figma frames, interactive states and detailed visual approval remain outstanding.

## Verification and performance

The production build succeeded. Previous large entry and map bundles were approximately 904 KB and 914 KB uncompressed. Phase 6.1 produced an approximately 407 KB entry, 461 KB chart chunk and 265 KB map chunk. Page modules load on demand. These are build artifact sizes, not measured end-user load times. The map uses lower-resolution country geometry, which reduces geographic detail at high zoom.

The local Ollama validation script returned `AVAILABLE` with the expected `get_inventory_status` tool. The first live browser attempt returned an Ollama-unavailable error. An isolated retry passed, including opening the tool evidence panel. The model can be slow or unavailable under load.

The production build passed without a large-chunk warning. Browser verification covered desktop, tablet and mobile navigation, overflow, filtering, sorting, evidence, maps, calculators and simulations. The live model test is opt-in and was run separately.

## Fixing “Local Ollama service is unavailable”

The backend connects to `http://127.0.0.1:11434` by default and expects `qwen3.5:9b`. Keep Ollama running while the API and browser test execute.

1. In PowerShell, check the Ollama service and model:

```powershell
ollama list
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

2. If the request cannot connect, start Ollama in a separate PowerShell window and leave it open:

```powershell
ollama serve
```

3. Confirm the configured model is installed. Install it if it is missing:

```powershell
ollama pull qwen3.5:9b
```

4. In the project terminal, activate the project Python environment if one is used, then verify an actual tool call:

```powershell
python -m scripts.verify_ollama
```

5. After the verification succeeds, run the live browser check:

```powershell
$env:RUN_OLLAMA_E2E = "1"
$env:PLAYWRIGHT_CHROME = "1"
npm --prefix frontend run test:e2e -- --project=desktop --grep "local assistant tool evidence"
```

If the browser test still reports Ollama unavailable, retry once after the service is ready. If it persists, check that the API process uses the same `OLLAMA_URL` and `OLLAMA_MODEL` values as the terminal and check Ollama's service logs. A first attempt in Phase 6.1 failed, then a separate browser run passed in 38 seconds.

## Current issues and decisions

* Figma access is still unavailable to the connected integration. Screenshots support a visual review, but exact component dimensions and interaction states remain unverified.
* Shipment tracking lacks the reference movement map. A reliable shipment-to-lane association is needed before drawing individual movements.
* Some reference layouts use more detailed side panels and compact tables. Current panels prioritize available evidence and may differ in density.
* The local model depends on the configured Ollama service and available hardware. Model latency and tool selection can vary.
* Historical inbound is unverified, supplier qualification is unknown, and score weights and procurement rules need domain approval.
* Forecasts are statistical and per-material. Calibrated intervals, persisted evaluation and LightGBM remain open.
* Route optimization covers one load and estimated travel. There is no live GPS or traffic feed, multi-stop routing or order placement.
* Scenario results use a single paired seed. Confidence intervals and validated production impact remain open.
* Large operational tables currently fetch multiple pages for client-side summaries. Server-side aggregates and pagination should be evaluated for production scale.

## Next implementation plan

1. **Design acceptance.** Obtain accessible full-resolution frames and mobile specifications. Compare each screen at the same viewport, review interaction states with the design owner and record approved deviations.
2. **Frontend refinement.** Validate shipment lane mapping, add a movement map only where supported, refine compact evidence tables and implement remaining design details. Measure navigation and loading on representative devices.
3. **Data and model validation.** Obtain approved qualification, inbound and sourcing rules. Expand assistant evaluation across ambiguous questions, missing evidence and multiple turns. Add persisted model evaluation and calibrated uncertainty when validated.
4. **Production readiness.** Define live feed contracts, operational ownership and deployment requirements. Benchmark database queries and paginated views using representative volumes. Establish acceptance criteria and repeat integration and browser tests.

## Repository and operation

The repository is [Fleet](https://github.com/aman-kumar5/Fleet). See the [README](../README.md) for startup, ingestion and test commands. Use `python -m scripts.verify_ollama` with the configured local model for a live tool-call check. Run `npm --prefix frontend run build` and `npm --prefix frontend run test:e2e` for frontend verification.
