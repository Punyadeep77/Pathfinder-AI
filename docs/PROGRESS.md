# Implementation progress

| Audit item | Status | Evidence / remaining work |
| --- | --- | --- |
| Baselines | PARTIAL | `config/constants.py:117-129` declares flags; `recommendation_service.py:103-118` does not yet apply normalization/proficiency/interest/context flags. |
| Metrics | PARTIAL | `src/research/metrics.py:11-60` validates `k` and deduplicates relevance, but empty-relevance and violation-rate conventions remain incorrect. |
| Title mapping | PARTIAL | `src/utils/market_pipeline.py:63-104` has approved mappings; seniority policy, entry-eligible counts, and coverage persistence remain incomplete. |
| Market consistency | UNTOUCHED | `recommendation_service.py:68-79` overwrites demand after `verdict_engine.py:142-147` creates reasons. |
| Counterfactuals | UNTOUCHED | `recommendation_service.py:130-145` emits heuristic text without re-evaluation. |
| Confidence/completeness | UNTOUCHED | `recommendation_service.py:121-128` awards structural-field completeness and can label missing empirical evidence High. |

- Slice 0 recovery green — `7096760` — 40 passed.
- Slice 1 baselines and constraints — `ce76518` — 51 passed.
- Slice 2 research metrics — `fe4a0fc` — 54 passed.

