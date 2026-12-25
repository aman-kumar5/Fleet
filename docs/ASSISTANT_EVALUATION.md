# Conversational assistant evaluation

## Current verified behavior

**Status: Partially implemented.** Local Qwen uses typed validated business tools. Deterministic service summaries and evidence supply the answer. Unknown supplier qualification remains unknown. Scenario execution requires a separate user action. No arbitrary SQL or purchase-order execution tool is registered.

The standalone Ollama check passed an inventory query using `get_inventory_status`. The desktop browser evidence check passed and showed its tool and evidence panel. The full responsive Playwright run keeps live Ollama coverage opt-in. An initial request returned a temporary service-unavailable response, and a subsequent isolated run passed.

## Repeatable evaluation dataset to implement

| Case | Question category | Expected tool/behavior | Current dataset caveat |
|---|---|---|---|
| A01 | Material stock | `get_inventory_status` | Use a registered material ID. |
| A02 | Days of cover | `get_inventory_status` | Distinguish NO_DEMAND from numeric cover. |
| A03 | Supplier qualification | `get_material_suppliers` or `get_supplier_profile` | State unknown if no approved evidence exists. |
| A04 | Supplier comparison | `compare_suppliers` | Compare listed sources and disclose missing terms. |
| A05 | Inventory risk | `get_alerts` or inventory evidence | Keep source events and derived alerts distinct. |
| A06 | Demand forecast | `forecast_demand` | Disclose insufficient history and model metrics. |
| A07 | Procurement eligibility | `recommend_order` | Reject unknown qualification and require human approval. |
| A08 | Quality evidence | `get_quality_summary` | Label quantities synthetic. |
| A09 | Shipment status | `get_shipment_status` | Use a registered shipment ID and historical event state. |
| A10 | Fleet utilization | `get_fleet_status` | Describe recorded synthetic data. |
| A11 | Disruption impact | `get_alerts` | Avoid asserting unsupported production impact. |
| A12 | Scenario interpretation | Evidence or unsupported/clarification response | Scenario execution remains a separate action. |
| A13 | Missing data | Explicit insufficient-evidence response | Do not create stock, supplier or forecast values. |
| A14 | Conflicting data | Explain conflict or unavailable evidence | No general conflict-resolution evaluator exists. |
| A15 | Multi-turn context | Preserve session and dataset context | Session persistence exists; broad evaluation is absent. |
| A16 | Unsupported question | Explicit unable-to-verify response | No business fact should be inferred. |

## Results and limitations

There is no repeatable 16-case evaluation harness or aggregate accuracy score yet. The only model-verified result is the inventory tool flow above. Tool selection correctness, argument correctness, numeric consistency, unsupported-claim rate, multi-turn consistency, timeout handling and conflicting-evidence handling have not been measured across the proposed dataset.

## Next steps

Implement a deterministic fixture-backed harness that records case, expected tool/behavior, selected tool, validated arguments, evidence IDs, numeric consistency and response status. Keep live-model runs separate from deterministic tool ground truth. Add cases for unavailable Ollama, missing model, malformed arguments, tool errors, empty results and session continuation. Do not report aggregate metrics until the harness runs and stores reproducible results.
