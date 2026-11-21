# Pathfinder AI — Architecture

Purpose: Describe the implemented structure, boundaries, and data flow.

## Product flow

```text
Natural-language input → ContextExtractor → UserContext → targeted clarification
→ CareerIdentity → RecommendationService → RealityEngine → VerdictEngine
→ primary recommendations / exploration → Streamlit or terminal presentation
→ evidence-only discussion
```

`ContextEngine` builds a `CareerIdentity` only after applicable required constraints are available. `RecommendationService` loads controlled roles from SQLite, runs a separate hard-constraint filter before ranking, evaluates surviving roles, and separates recommendations, exploration, and exclusions. It produces deterministic components, confidence, evidence completeness, uncertainty, counterfactuals, and a best realistic alternative. The local discussion service answers only from selected verdict evidence.

## Layering and LLM boundary

The intended layering rule is UI → services → engines/context → models/database. Engines are pure computations over inputs: no network, file I/O, LLM client, or Streamlit imports. `ContextExtractor` is an exception to that purity: it reads the seed CSV vocabulary.

There is no LLM provider integration. `EvidenceDiscussionService` is deterministic and explains verified verdict evidence only; no explanation or discussion path decides or overrides a verdict.

## Market-data pipeline

```text
Source → Collection → Raw → Validate → Clean → Normalize → DB
→ Analytics / ML → Decision engines
```

The implemented controlled-data path is `scripts/generate_seed_dataset.py` / `scripts/generate_skill_taxonomy.py` → `ETLPipeline` (validate, preprocess, CSV) → `create_database` → `DatabaseLoader`. The separate opt-in empirical path is `resource/indian_tech_jobs_2026.csv` → `TechMarketPipeline` validation/aggregation → `market_sources` + `market_observations`. Collection, staging/atomic promotion, fallback, and ML remain unimplemented.

## Module map

| Path | Implemented responsibility |
| --- | --- |
| `src/context/` | Regex/CSV-backed extraction, user-type detection, constraint policy, clarification, and `UserContext`. |
| `src/engines/identity/` | Builds `CareerIdentity`. |
| `src/engines/reality/` | Skill, timeline, experience, interest, market-score, and negative-preference evidence. |
| `src/engines/verdict/` | Converts evidence into a rule-based verdict. |
| `src/services/` | Multi-role recommendation orchestration and deterministic evidence discussion. |
| `src/models/` | Dataclasses for identities, roles, and verdicts. |
| `src/database/` | SQLite connection, schema creation, loading, and role/skill queries. |
| `src/utils/` | ETL, preprocessing, validation, and helpers. |
| `src/visualization/` | Dashboard-related module; the active Streamlit UI is root `app.py`. |
| `config/` | Settings, schema constants, and logging configuration. |

## Data boundary

Decision logic receives normalized `CareerRole` records. The current role and taxonomy data are seed data, not live market data; provenance and known gaps are in [MARKET_DATA.md](MARKET_DATA.md).
