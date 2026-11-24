# Pathfinder AI — Current State

Purpose: Record verified implementation status and reproducible checks.

Last updated: 2026-11-25.

## Implemented and verified

- Natural-language terminal and Streamlit flows use `ContextEngine` for regex- and CSV-vocabulary-based extraction, user-type detection, and one-at-a-time clarification. Common CSE Data Science wording is recognized as a specialization without a redundant branch question.
- The Streamlit presentation layer provides branded guest entry; safe chat rendering; real clarification and analysis states; data-driven primary recommendation cards with deterministic evidence; and compact, expandable exploration cards with why-not-primary evidence. It now uses the local Indigo Dye & Madder theme and exposes separate Analysis, Career Blueprint, Evidence & Chat, Compare, and Market Explorer tabs. Charts use stored verdict evidence only; the final-score chart reflects the engine's actual six configured components, while individual market dimensions remain evidence views. Pure verdict view models and the guest-to-results AppTest flow are covered.
- Market Explorer is implemented as a separate pre-analysis catalogue surface. It loads all roles from SQLite, derives Domain (`industry`) and Subdomain (`domain`) filters from database values, supports case-insensitive career-name search, and exposes available role details without recommendation logic.
- SQLite schema creation, seed generation, validation/preprocessing, and loading are implemented. The throwaway-copy pipeline completed with 29 role rows and 101 skill rows.
- Rule-based Reality and Verdict engines calculate skill, interest, timeline, experience, score, and risk evidence. Structured negative preferences can make a role `Not Recommended Currently`; primary recommendations are separate from exploration.
- Skill aliases are deterministically normalized. Matching uses proficiency and distinguishes matched, partial, core-missing, and optional-missing skills.
- A dedicated hard-constraint stage excludes conflicting roles before ranking and exposes exclusion reasons separately from exploration.
- Opt-in tech-market ingestion validates and aggregates the supplied posting file into provenance-bearing SQLite observations.
- Evaluated ML compensation modeling (`src/ml/data_loader.py`, `src/ml/salary_predictor.py`, `src/ml/evaluator.py`) ingests 2,863 verified Indian job market observations across tech postings and fresher records. 5-Fold cross-validation benchmarks Baseline (MAE: 5.41 LPA, R²: 0.359), Ridge Regression (MAE: 5.21 LPA, R²: 0.475), and Random Forest (MAE: 4.80 LPA, R²: 0.533). Predictions, range bounds, and model confidence are integrated into `CareerVerdict` and `RecommendationService`.
- Career Blueprint Engine (`src/engines/blueprint/blueprint_engine.py`) generates a personalized 4-phase milestone preparation roadmap, portfolio capstone projects, interview preparation strategies, and study hours calibration based on identified skill gaps and timeline constraints.
- Grounded RAG knowledge retriever and generator (`src/rag/`) indexes 13,170 verified knowledge chunks across role taxonomies, real labor market observations, and project curricula. Connects to local Ollama with deterministic fallback for citation-backed career discussion (`EvidenceDiscussionService`).

## Partial

- Timeline feasibility, gap, and match score use the minimum stated duration across all timelines. This conservative policy prevents a longer secondary window from masking an earlier deadline.

- Extraction is deterministic and vocabulary-based, not robust natural-language understanding. It records a single maximum timeline, not separate deadlines.
- User/skill/preference/verdict tables exist in SQLite but current services do not persist to them.
- Mechanical/manufacturing seed coverage exists (5 roles), but the dataset remains mostly technology-focused and its market fields are seed values.
- Streamlit server binding cannot be verified in this sandbox (`PermissionError: Operation not permitted`), although `streamlit.testing.v1.AppTest` verifies guest entry, clarification, known-profile results, and exploration rendering.
- The intended layering is partly violated: `ContextExtractor` reads seed CSV files directly.
- Empirical evidence is exact-title matching from one supplied source; collection/version/license verification, staging/atomic promotion, and fallback remain incomplete.

## Not implemented yet

- Scraper, raw-source collection, Update Market Data action, dataset versioning, staging/atomic promotion, and fallback status.
- Multi-domain coverage beyond the current technology-heavy and five mechanical/manufacturing roles.

## Known limitations

The following behavior was confirmed in a throwaway copy with the specified inputs:

- Inputs A and B retain only 7 months from the stated 6–7 month off-campus and 1 month on-campus timelines; the 1-month deadline is not represented separately.
- Inputs A and B extract the TCS Ninja offer as 3.46 LPA. Code passes it to Streamlit display; the verdict engines do not use this offer in scoring.
- For B, mechanical roles are evaluated: Graduate Engineer Trainee (Mechanical) and Mechanical Design Engineer are Neutral; Production, Quality, and Maintenance Engineer are Not Recommended Currently. No role is primary, so terminal mode displays only its all-trade-offs message; the Streamlit exploration tab lists evaluated roles.
- The current data has mixed `role_characteristics` formats. Broader skill-family/substitution relationships are not implemented.

## How to verify

- `python -m pytest` in the workspace: `68 passed` (with third-party protobuf deprecation and local scikit-learn model-version warnings).
- In `/private/tmp/pathfinder_verify_docs_20261001`, `python pipeline.py` using the copied existing environment: completed successfully; generated/loaded 29 roles and 101 skills. This did not modify workspace data.
- A fresh venv was created in a throwaway copy and `pip install -r requirements.txt` was attempted. It could not download `altair==6.2.2` because DNS/network access was unavailable, so fresh-install verification is unverified.
- `streamlit run app.py --server.headless true --server.port 8501` could not bind a port in this sandbox (`PermissionError: Operation not permitted`); server verification is unverified in this environment. No server was left running.
- The copied virtual environment is not relocatable for its test launcher (`No module named pytest`), so tests were verified from the workspace rather than asserted as a fresh-copy result.
