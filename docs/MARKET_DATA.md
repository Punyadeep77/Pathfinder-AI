# Pathfinder AI — Market Data

Purpose: Record provenance and limits for controlled seed data and optional empirical evidence.

## Implemented empirical ingestion

`resource/` is a staging area, not a production database. The explicit `python -m scripts.ingest_market_data` command validates and aggregates `indian_tech_jobs_2026.csv` into provenance-bearing `market_sources` and `market_observations` tables. It records posting count, fresher-friendly share, median experience, disclosed-salary median (only when at least five values are disclosed), and work-mode shares. It rejects duplicate posting IDs, blank role names, and negative salary/experience values. For reviewed canonical-role mappings, its posting count is the priority market-demand input; demand is log-scaled against the highest mapped count in the same source. Seed demand is used only when no reviewed mapping exists or the empirical source is unavailable.

The source's exact Kaggle version and license remain unverified, so its provenance status is `partial`. The local `scraped_at` values are all `2025-06-10`; that stored collection date, rather than the filename's “2026”, is the only available collection-date signal. Its counts are the priority demand input for reviewed mapped roles, but coverage remains incomplete and the file is strongly skewed toward data-role titles.

The repository contains seed data only. No source URL, license/terms, supplied date, or raw third-party file is documented in the repository. The raw files mentioned by the seed-generator comment are outside the repository, so their contents and the calculation used for each derived salary cannot be independently reproduced here.

| Dataset | Source | License / terms | Rows | Date supplied | How used |
| --- | --- | --- | ---: | --- | --- |
| `data/seed/seed_roles.csv` | unknown | unknown | 29 | unknown | Seed role catalog; loaded into SQLite `roles` after ETL. |
| `data/seed/skill_taxonomy.csv` | unknown | unknown | 111 | unknown | Seed skill vocabulary; loaded into SQLite `skill_taxonomy` and read by the extractor. |

## Mechanical-role seed update

`scripts/generate_seed_dataset.py` says the entry-level salaries and skills for roles 25–29 are derived from supplied Indian job-market workbooks and listings; their names, URLs, licenses, dates, and raw files are not present in this repository. The script sets salary midpoints for those roles to 2.9, 2.4, 2.5, 3.2, and 2.5 LPA respectively, and supplies required/preferred skills from the generator.

For those five roles, `average_salary_lpa` and the stated skills are the only fields identified by the generator comment as derived. The generator hand-sets `market_demand_score`, `growth_score`, `competition_score`, `automation_risk_score`, and `preparation_months` (as well as the work-characteristic fields). The differentiated competition, growth, and automation values are manually estimated seed values, not live market measurements.

To reproduce generated seed records, run `python pipeline.py` only in a throwaway copy: it regenerates `data/seed/`, `data/processed/`, and `data/database/`. Reproducing the underlying third-party-derived values requires the missing raw files and transformation method; both are TBD.

| Resource file(s) | Code status | Verified local facts / caution |
|---|---|---|
| `skills-2026-overall.csv`, `skills-2026-by-role.csv` | Staging only; not read by current code | 250 and 450 rows respectively. Potential future skills evidence; source/license/provenance remain unverified. |
| `ai-2026-by-seniority.csv` | Staging only; not read by current code | 8 rows. Potential future AI-demand summary; source/license/provenance remain unverified. |
| `indian-job-market-dataset-2025.xlsx` | Staging only; not read by current code | 97,929 rows. Potential broad market source; no code consumes it and provenance is unverified. |
| `job_market_india.csv` | Staging only; not read by current code | 835 rows. Potential exploratory source; no code consumes it and provenance is unverified. |
| `Indian_Fresher_Salary_Skills_2025.csv` | Used only by `src/ml/data_loader.py` for salary-model features | 500 rows, zero null cells, and an even 51–69 row spread across 8 roles. Treat provenance as unverified and the unusually clean/even distribution as possibly synthetic. |
| `indian_tech_jobs_2026.csv` | Used by `scripts/ingest_market_data.py` and `src/ml/data_loader.py` | 23,201 rows; 6 role categories; all rows scraped on 2025-06-10; median required experience 4 years; 11.93% salary disclosure. Reviewed lexical title mapping currently covers 11,991 postings (51.68%). The filename’s “2026” is not a collection date. |
| `.DS_Store` | Ignored by application code | Local macOS metadata; not a dataset. |
