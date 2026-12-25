# Performance report

## Frontend build

**Status: Implemented, verification pending.** Phase 6.1 introduced route/page and chart code splitting and reduced country geometry. The measured Vite outputs changed from approximately 904 KB entry plus 914 KB map chunks to the following uncompressed output on the current build:

| Chunk | Current size |
|---|---:|
| Entry | 407.02 KB |
| Charts | 461.15 KB |
| Map | 265.41 KB |
| Operations | 19.50 KB |
| Workflows | 18.79 KB |

The build completed without the previous large-chunk warning. These are build artifact sizes, not network waterfall or user-perceived load benchmarks.

## Backend measurements

No representative API latency, query-count, query-plan, forecast, scenario or ingestion benchmark has been run in this milestone. The frontend currently retrieves bounded API pages in sequence for some client-side tables and summaries. It should be profiled before replacing established query patterns.

## Follow-up measurements

Use representative dataset sizes and report warm/cold response times, request counts, payload bytes, browser transfer/parse time, table interaction latency and database query plans. Record the hardware, browser, build hash and dataset version so results can be repeated.
