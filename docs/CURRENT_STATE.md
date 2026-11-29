# Pathfinder AI — Current State

Purpose: Record verified implementation status and reproducible checks.

Last updated: 2026-11-29.

## Implemented and verified

- Natural-language terminal and Streamlit flows use `ContextEngine` for regex- and CSV-vocabulary-based extraction, user-type detection, and one-at-a-time clarification. Common CSE Data Science wording is recognized as a specialization without a redundant branch question; reviewed work-preference phrases such as “working with data” and “dashboards” map to Data Analytics without treating an education specialization as a career interest. Explicit “I know Python, SQL …” lists produce Intermediate skill evidence, while explicit basic/beginner wording takes precedence.
- The Streamlit presentation layer provides branded guest entry; safe chat rendering; real clarification and analysis states; data-driven primary recommendation cards with deterministic evidence; a separate Reachable With Preparation section; and compact, expandable exploration cards with why-not-primary evidence. It now uses the local Indigo Dye & Madder theme and exposes separate Analysis, Career Blueprint, Evidence & Chat, Compare, and Market Explorer tabs. Charts use stored verdict evidence only; the final-score chart reflects the engine's five configured components, while individual market dimensions remain evidence views. Pure verdict view models and the guest-to-results AppTest flow are covered.
- Market Explorer is implemented as a separate pre-analysis catalogue surface. It loads all roles from SQLite, derives Domain (`industry`) and Subdomain (`domain`) filters from database values, supports case-insensitive career-name search, and exposes available role details without recommendation logic.
- SQLite schema creation, seed generation, validation/preprocessing, and loading are implemented. `python pipeline.py` builds the canonical 29-role/111-skill catalog and then loads validated priority Kaggle market observations.
- Rule-based Reality and Verdict engines calculate skill, interest, timeline, experience, score, and risk evidence. Exact role/domain interest remains strongest; controlled related-role families receive deterministic related-interest evidence. Structured negative preferences can make a role `Not Recommended Currently`; primary recommendations are separate from Reachable With Preparation and exploration.
- Skill aliases are deterministically normalized. Matching uses proficiency and distinguishes matched, partial, core-missing, and optional-missing skills.
- A dedicated hard-constraint stage excludes conflicting roles before ranking and exposes exclusion reasons separately from exploration.
- Opt-in tech-market ingestion validates and aggregates the supplied Kaggle posting file into provenance-bearing SQLite observations. For roles with reviewed mappings, log-scaled mapped posting counts are now the priority market-demand score; seed demand is an explicit fallback only for roles without mapped empirical evidence or when that source is unavailable. The source still supplies no safe replacement for role constraints, preparation time, or canonical required skills.
- The ETL pipeline derives role skills into provenance-bearing `role_skill_stats` from the supplied aggregate role-skill file and reviewed mapped job-posting skills. Coverage thresholds are Core ≥40%, Important 15–40%, and Optional <15%. Reality evaluation uses curated rows first; `seed_role_catalog` skill rows are a labelled fallback for uncovered roles.
- `pipeline.py` now builds seed and market evidence through one raw → validate → clean → normalize → staging → curated flow. It records rejected market rows with explicit reasons, promotes the staged SQLite database and processed files atomically only after every stage succeeds, and retains the last valid curated dataset if a staged build fails.
- Evaluated ML compensation modeling (`src/ml/data_loader.py`, `src/ml/salary_predictor.py`, `src/ml/evaluator.py`) trains on 2,829 deduplicated/winsorized Indian job-market observations with source as a feature. Five-fold row-wise CV reports Baseline/Ridge/Random Forest MAE of 5.25/5.03/4.70 LPA (R² 0.391/0.495/0.548); stricter role-held-out GroupKFold reports 8.01/5.12/5.06 LPA (R² -0.232/0.419/0.426) across 10 role groups. The UI exposes only a range and confidence for role families present in training; unseen roles show no-model-evidence rather than an invented estimate, and salary never affects a recommendation or verdict.
- Career Blueprint Engine (`src/engines/blueprint/blueprint_engine.py`) generates a personalized 4-phase milestone preparation roadmap, portfolio capstone projects, interview preparation strategies, and study hours calibration based on identified skill gaps and timeline constraints.
- Grounded RAG knowledge retriever and generator (`src/rag/`) indexes 69 verified knowledge chunks across role taxonomies, available labor market observations, and project curricula. It can call a local Ollama endpoint (30-second timeout) and otherwise uses a deterministic, citation-backed fallback for career discussion (`EvidenceDiscussionService`).
- A reviewable, synthetic 48-persona benchmark covers students, freshers, career switchers, and professionals. It compares all five configured decision variants at K=5 on Precision, Recall, NDCG, MRR, and constraint-violation rate; every acceptable-role label is explicitly marked `expert_review_required`, so the current results are provisional rather than a performance claim.

## Partial

- Multiple stated timeline windows are retained and assessed independently. The overall context remains conservative when a required deadline is missing or short.

- Extraction is deterministic and vocabulary-based, not robust natural-language understanding. It retains explicit timeline windows but does not infer unstated deadlines.
- User/skill/preference/verdict tables exist in SQLite but current services do not persist to them.
- Mechanical/manufacturing seed coverage exists (5 roles), but the dataset remains mostly technology-focused and its market fields are seed values.
- Streamlit server binding cannot be verified in this sandbox (`PermissionError: Operation not permitted`), although `streamlit.testing.v1.AppTest` verifies guest entry, clarification, known-profile results, and exploration rendering.
- Local Ollama endpoint availability is environment-dependent and was not verified here; the deterministic discussion fallback is the verified path when it is unavailable.
- The intended layering is partly violated: `ContextExtractor` reads seed CSV files directly.
- Empirical evidence uses reviewed lexical title normalization plus reviewed contextual rules that require source role category, skill domain, and an approved required-skill signal to agree. On the supplied posting file, coverage increased from 11,991 of 23,201 postings (51.68%) to 17,112 (73.75%); 5,121 rows use the contextual rule. Collection/version/license verification remain incomplete.

## Not implemented yet

- Scraper, raw-source collection, Update Market Data action, and dataset versioning.
- Multi-domain coverage beyond the current technology-heavy and five mechanical/manufacturing roles.

## Known limitations

The following limitations remain after the verified flows:

- Existing-offer extraction can identify an offer amount, but the verdict engines do not use that offer in scoring.
- Role-specific outcomes remain bounded by the 29-role seed catalog; they are not evidence of complete coverage for any broader domain.
- Generated data uses pipe-delimited `role_characteristics`; the preprocessor tolerates and migrates legacy bracketed values. Broader skill-family/substitution relationships are not implemented.
- The current catalog has only 29 roles. Roles outside its technology-heavy and five mechanical/manufacturing seed areas have no catalogue-backed recommendation.
- The empirical posting source maps only reviewed lexical aliases and is skewed toward data roles. Its mapped counts are the priority demand source only for covered roles; other roles use seed-demand fallback, so market-score coverage is incomplete.
- Salary ML is supportive only: it returns a range for trained role families and no model evidence for unseen role families. Its sources are mixed and selection-biased toward experienced postings and a small, possibly synthetic fresher dataset.
- Benchmark labels are synthetic and awaiting expert review. They are useful for regression comparison, not a substitute for a held-out real-user evaluation.

## How to verify

- `pytest` in the workspace: 125 passed; one pre-existing golden-persona failure remains because “no professional experience” is not extracted as `experience_years=0` for the mechanical-student-to-data input (with two third-party protobuf deprecation warnings).
- `python scripts/run_persona_benchmark.py --k 5` runs the labelled 48-persona configuration comparison without salary-model enrichment; see the runner output for the current provisional scores.
- `python pipeline.py` in the workspace: completed successfully; generated/loaded 29 roles and 111 skills.
- A fresh venv was created in a throwaway copy and `pip install -r requirements.txt` was attempted. It could not download `altair==6.2.2` because DNS/network access was unavailable, so fresh-install verification is unverified.
- `streamlit run app.py --server.headless true --server.port 8501` could not bind a port in this sandbox (`PermissionError: Operation not permitted`); server verification is unverified in this environment. No server was left running.
- The copied virtual environment is not relocatable for its test launcher (`No module named pytest`), so tests were verified from the workspace rather than asserted as a fresh-copy result.
