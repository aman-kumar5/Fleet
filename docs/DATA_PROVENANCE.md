# Data provenance

| Label | Meaning | Use |
|---|---|---|
| REAL_MASTER | Workbook-derived material and supplier identities and listed pairs | Preserve original IDs and values |
| DERIVED_FROM_REAL_MASTER | Review flags or analysis of the master alone | Review only, no automatic merges |
| SYNTHETIC_OPERATIONAL | Simulated or inferred operations, prices, locations, capacity and performance | Prototype analytics only |
| SYNTHETIC_CANDIDATE | Fictional unqualified alternative suppliers and quotes | What-if scenarios only |
| MODEL_PREDICTION | Output of an identified model and prediction timestamp | Show version, horizon and uncertainty |
| SIMULATION_OUTPUT | Results of a scenario run | Show assumptions, seed and uncertainty |

Any metric using synthetic operational inputs is synthetic even when it references a real master ID. The original files use the broader label SYNTHETIC. The audit dictionary supplies the more specific classification. No synthetic metric represents actual KOHLER performance.

The original `master/data_quality_flags.csv` is preserved. The v1 derived copy corrects only its provenance label. Ground-truth supplier parameters are evaluation-only and must be excluded from training, inference and assistant evidence.

Locations are inferred or simulated. The route distance method is Haversine multiplied by 1.28. This is an assumed road-distance proxy, not an actual route or measured saving.
