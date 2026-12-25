# SupplyChainIQ design handoff

## Current implementation

The responsive prototype follows this written handoff. Phase 6.1 reviewed the supplied desktop overview screenshots. The connected account still cannot access the file, and detailed frame and interaction-state parity remain unverified. See [the Phase 6.1 review](PROJECT_STATUS_AND_PLAN_PHASE_6_1.md) and [the implemented design system](DESIGN_SYSTEM.md).

## Design source

The Figma file [SupplyChainIQ — Control Tower](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtN) contains the desktop designs, foundations and reusable components. The [Executive Dashboard](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtN?node-id=6-362) is the primary review screen. The [assistant](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtN?node-id=7-882) shows the proposed evidence workflow.

The desktop screenshots show snapshot-oriented dashboard layouts. Master identities and relationships are supplied master data. Operational quantities, performance, locations and events in the prototype are synthetic. The local assistant has passed an inventory tool-call test. Forecasts and route assignments have limited prototype evaluation and are not operational approvals.

## Foundations

* Inter is the chosen typeface. Display 32, page title 30, section 18, body 14, labels 12 and captions 11 px. Metrics use 29 px semibold.
* The color variables in Figma define the palette. Navy `#102B38` anchors navigation, teal `#007F82` marks data and interaction, and dark teal `#00656A` marks primary actions. The background is `#F2F5F6`, surface `#FFFFFF`, border `#DCE5E8`, text `#102B3A` and secondary text `#526875`.
* Green `#16734E` means healthy, amber `#A45C00` means attention, red `#B8323E` means critical, and blue `#356DB0` means informational. Always pair color with a text label.
* Use 4, 8, 12, 16, 20, 24, 32, 40 and 48 px spacing. Cards use a 12 px radius and 1 px border. Controls use 7–8 px corners and a 36 px desktop height. Status badges use rounded ends.
* Figma includes navigation, buttons, status, KPI, insight and search components. Extend these with consistent hover, focus, disabled and loading states during the next design pass. The numbered navigation markers are the current visual treatment.
* Charts use teal for the primary series, blue for comparison, muted grid lines and explicit units. Include date range and denominator in the subtitle. Use accessible tables for exact values.

## Screen inventory

| Screen | Desktop node | Primary interaction |
|---|---|---|
| Executive Dashboard | [6:362](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-362) | Open a priority signal or low-cover material |
| Supplier Intelligence | [6:666](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-666) | Inspect supplier evidence and listed dependencies |
| Material Intelligence | [6:845](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-845) | Inspect material stock and source relationships |
| Demand Forecasting | [6:1024](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-1024) | Select a material and compare evaluated forecast intervals |
| Inventory Management | [6:1202](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-1202) | Change cover window and inspect the calculation |
| Fleet Management | [6:1378](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-1378) | Filter vehicle class and inspect trip utilization |
| Route Optimization | [6:1553](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-1553) | Inspect estimated lanes and compare feasible assignments |
| Shipment Tracking | [6:1838](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-1838) | Open the historical event timeline |
| Disruption Monitoring | [6:2123](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-2123) | Inspect an event and linked materials |
| Digital Twin | [6:2298](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-2298) | Edit assumptions, run and compare scenarios |
| Conversational AI | [7:882](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=7-882) | Expand tool results and follow evidence references |
| Data and Model Monitoring | [6:2470](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-2470) | Inspect audit checks and model readiness |
| Procurement Optimization | [6:2649](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-2649) | Review feasible order calculations before approval |
| Quality Intelligence | [6:2824](https://www.figma.com/design/MabiRpGdtNieDkvjLnBYtNn?node-id=6-2824) | Inspect receipt and inspection evidence |

## Responsive behavior

These are proposed implementation rules. Dedicated mobile frames and connected Figma prototype interactions remain to be added when Figma editing is available.

* At 1280 px and above, use the 232 px navigation rail, 24–32 px content gutters, four KPI columns and a two-thirds / one-third primary and evidence grid.
* At 768–1279 px, collapse the rail to a 64 px icon rail with accessible labels. Use two KPI columns where four no longer fit. Stack side panels below charts when the main column would fall under 560 px.
* Below 768 px, use a top bar with a navigation drawer, 16 px gutters, two KPI columns and one content column. Below 400 px, use a single KPI column if labels wrap.
* Keep maps at least 220 px high. Layer controls and zoom remain accessible. Tables scroll horizontally with a visible scroll cue and preserve the primary ID column. A row opens a full-height sheet on mobile.
* Stack assistant evidence below the answer on mobile. Keep the composer reachable and avoid covering content with the keyboard. The desktop evidence panel becomes a sheet on demand.
* Preserve text zoom and keyboard focus. Do not hide provenance, reference date or status at any breakpoint.

## Interaction contracts

* Navigation selects the matching page and updates the breadcrumb. Filters open a sheet with date, material, supplier and status controls where applicable. Apply updates the view and shows active filter chips. Reset restores the snapshot defaults.
* Table headers toggle ascending and descending order. Selecting a row opens a detail sheet with its ID, source, calculation inputs and linked records. Escape closes the sheet and returns focus to the trigger.
* Map layers toggle estimated lanes and simulated sites. Selecting a marker opens its location and linked records. Distances are Haversine-based estimates, and no live positions are available.
* Chart hover and keyboard focus expose the same values and units. Forecast intervals appear only when a model has produced evaluated output. Historical weeks exclude the incomplete snapshot week.
* The assistant shows each tool name, execution state, inputs and evidence IDs. Expandable calculation details show deterministic inputs and formulas. Insufficient evidence has an explicit response. Recommendations require human approval.
* Scenario results are labelled SIMULATION_OUTPUT and include seed, assumptions and intervals. Draft controls remain separate from baseline values. Candidates are always NOT_QUALIFIED.
* Every screen distinguishes REAL_MASTER, DERIVED_FROM_REAL_MASTER, SYNTHETIC_OPERATIONAL, SYNTHETIC_CANDIDATE, MODEL_PREDICTION and SIMULATION_OUTPUT where relevant.

## Implementation gate

Review the Figma desktop screens and proposed responsive rules before starting the frontend. Implement with React, TypeScript, Vite, Tailwind CSS and shadcn/ui after approval. Use Recharts for ordinary charts, Leaflet for the schematic map and Plotly for complex simulation views if needed. Run Playwright at desktop and mobile widths and check all navigation, filters, sorting, sheets and evidence controls.

Context7 documentation was consulted for React, TypeScript, Tailwind CSS, shadcn/ui, Vite, Recharts, Leaflet, Plotly.js and Playwright. Pin versions when implementation begins and verify against the selected versions.
