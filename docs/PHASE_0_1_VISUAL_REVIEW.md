# Phase Zero and Phase One frontend visual review

## Scope and baseline

The review started from `f1a8367` on `main`. The working tree contained an untracked Word lock file in `docs`. It was left untouched. No backend business logic was changed.

The written handoff identifies 14 desktop nodes and describes tokens, layout and interaction intent. The connected Figma account could not open either file key in the handoff, `MabiRpGdtNieDkvjLnBYtN` or `MabiRpGdtNieDkvjLnBYtNn`. No supplied screenshot files were found in the workspace or local attachment directory. The Figma session requests returned an access error.

The observations below come from the running application at 1440, 1024 and 390 px widths, with the historical prototype dataset. Desktop screenshots were inspected for all 14 routes. Tablet and mobile screenshots were also captured, with focused inspection of navigation, charts, tables and map layout. The written handoff was used for intent. Every reference-specific comparison remains pending until accessible approved frames or screenshots arrive. Exact Figma parity is unverified.

## Screen-by-screen review

| Screen and route | Handoff node | Observed implementation and action | Reference review |
|---|---|---|---|
| Executive Dashboard `/` | 6:362 | KPI cards, cover chart, signals and material table share the existing visual language. Mobile previously stacked all KPI cards at 390 px, pushing signals below the fold. Two columns now fit at this width. | Pending comparison of KPI order, spacing and signal treatment. |
| Supplier Intelligence `/suppliers` | 6:666 | The chart displayed a single UNKNOWN bar because qualification is unknown for every supplier. It now shows suppliers by number of listed materials, with a 5+ group. Qualification remains visible in the table. | Pending comparison of supplier score and dependency presentation. |
| Material Intelligence `/materials` | 6:845 | Cover distribution and material records render with linked evidence. Mobile tables could hide trailing columns without a cue. Overflow guidance and keyboard access are now provided. | Pending comparison of material detail hierarchy and linked-source sheet. |
| Demand Forecasting `/demand` | 6:1024 | History, model selection and projection panels render. Chart animation could leave a partially drawn line during inspection. Charts now render without entry animation. | Pending comparison of forecast axes, evaluation layout and any approved interval treatment. |
| Inventory Management `/inventory` | 6:1202 | Cover windows, filters and records are visible. Mobile table overflow now has a scroll cue and keyboard focus. | Pending comparison of window controls, table columns and detail sheet. |
| Procurement `/procurement` | 6:2649 | Feasibility controls and order evidence render. The status chart is legible at desktop width. Mobile form and table layout need reference review. | Pending comparison of the review form and approval-state presentation. |
| Quality Intelligence `/quality` | 6:2824 | Inspection results and record details render with status badges. The shared category chart uses horizontal labels when labels are long. | Pending comparison of quality summary emphasis and inspection drill-down. |
| Fleet Management `/fleet` | 6:1378 | Vehicle and trip tabs render. Trip filtering previously applied the vehicle-type field while offering vehicle IDs. Filtering now uses the same vehicle ID field as the selector and chart. | Pending comparison of utilization visualization and trip detail. |
| Route Optimization `/routes` | 6:1553 | Map, zoom, reset and lane calculator render. The mobile dataset label was clipped; the compact selector now shows a readable label. | Pending comparison of map extent, markers, controls and calculator placement. |
| Shipment Tracking `/shipments` | 6:1838 | Status chart and event evidence render. The shared table now indicates horizontal overflow on narrow screens. | Pending comparison of timeline design and shipment status treatment. |
| Disruption Monitoring `/disruptions` | 6:2123 | Long category labels overlapped at desktop, tablet and mobile widths. Horizontal category bars now give labels a dedicated axis. | Pending comparison of event grouping, severity and priority layout. |
| Digital Twin `/simulations` | 6:2298 | Scenario form and history render. The comparison appears after a run. Shared mobile selector and navigation corrections apply. | Pending comparison of scenario controls, results and empty state. |
| AI Assistant `/assistant` | 7:882 | Conversation and evidence panels stack on mobile. The composer remains visible in the conversation panel. Shared mobile selector correction applies. | Pending comparison of tool execution states and evidence expansion. |
| Data & Model Monitoring `/monitoring` | 6:2470 | Registry, model readiness and validation panels render. Dense model details remain readable in the current layout. Shared table overflow guidance applies. | Pending comparison of monitoring hierarchy and evidence presentation. |

## Shared corrections

* The desktop navigation footer showed a collapse icon without an action. It now collapses and expands the rail with labelled controls. Narrow widths retain the existing automatic navigation behavior.
* The mobile dataset selector uses a compact visible label and retains the native selector with full version options. The full selected version is available in the control title.
* Long category labels use horizontal bars. Supplier coverage uses listed material counts. Entry animations are disabled to keep charts immediately legible.
* Tables show a horizontal-scroll hint only when their content overflows. The scroll region can receive keyboard focus.
* Mobile KPI cards use two columns at 390 px and stack below 341 px. Existing colors, type, borders and spacing tokens remain in use.

## Verification

The initial Python suite passed 32 tests with one skipped and seven subtests passed. The initial production build passed with large-chunk warnings. The skipped PostgreSQL integration test was not rerun as part of this frontend-only task.

The first Playwright launch used relative paths from the frontend directory and could not start the demo. A subsequent run was interrupted while screenshot capture and tests competed for resources. The complete final suite passed 67 tests with 5 skips across desktop, tablet and mobile. Three skips cover the optional local Qwen test and two cover the desktop-only navigation control. The final TypeScript and Vite production build passed with large-chunk warnings.

On Windows, the Playwright web-server teardown left the disposable PostgreSQL process running and held the test runner open. The test cluster was stopped manually, after which the runner exited successfully. The demo test harness should be checked for reliable Windows teardown in a separate task.

## Pending review

Obtain accessible approved Figma frames or screenshots with viewport dimensions and version information. Compare each route at the matching size, including populated, empty, loading and error states where available. Record specific deviations before changing tokens or layouts. Check tablet and mobile references if supplied. Review the remaining large JavaScript chunk warnings separately from visual parity.

## Recommended next task

Complete reference reconciliation once the approved frames are accessible. Prioritize any verified hierarchy or interaction differences, then run the production build and browser suite again. Keep backend logic outside this work.
