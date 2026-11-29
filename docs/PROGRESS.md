# Implementation progress

| Audit item | Status | Evidence / remaining work |
| --- | --- | --- |
| Baselines | IMPLEMENTED | `DECISION_CONFIGURATIONS` are evaluated by `src/research/benchmark.py` for all five configured variants at a fixed K with deterministic tie ordering. |
| Metrics | IMPLEMENTED | `src/research/metrics.py` validates k, deduplicates relevance, excludes undefined-relevance profiles from MRR, and treats an empty recommendation list as zero observed constraint violations. |
| Title mapping | PARTIAL | `src/utils/market_pipeline.py:63-104` has approved mappings; seniority policy, entry-eligible counts, and coverage persistence remain incomplete. |
| Market consistency | UNTOUCHED | `recommendation_service.py:68-79` overwrites demand after `verdict_engine.py:142-147` creates reasons. |
| Counterfactuals | UNTOUCHED | `recommendation_service.py:130-145` emits heuristic text without re-evaluation. |
| Confidence/completeness | UNTOUCHED | `recommendation_service.py:121-128` awards structural-field completeness and can label missing empirical evidence High. |

- Slice 0 recovery green — `7096760` — 40 passed.
- Slice 1 baselines and constraints — `ce76518` — 51 passed.
- Slice 2 research metrics — `fe4a0fc` — 54 passed.

