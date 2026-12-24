# Data governance

The archive and `baseline/` are frozen. Verify `reports/baseline_hashes.json` before ingestion. Never run the original generator against the frozen tree.

Master identities and listed relationships are REAL_MASTER. Review flags are DERIVED_FROM_REAL_MASTER. Operational records are SYNTHETIC_OPERATIONAL. Candidate records are SYNTHETIC_CANDIDATE and remain NOT_QUALIFIED. Prediction and simulation outputs must carry their own model or run versions.

V2 outputs live under a new directory per run. The runner refuses to overwrite a directory and records input, generator and output hashes, configuration, seed, timestamp and reconciliation results. Offline ground truth has a separate loader and is excluded from operational features.

The database ingestion command verifies frozen input hashes and records a dataset version. Repeating the same version is a no-op when hashes match. Master ID changes cause ingestion to stop for review.
