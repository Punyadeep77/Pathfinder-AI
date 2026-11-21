# Pathfinder AI — Market Data

Purpose: Record provenance and limits for controlled seed data and optional empirical evidence.

## Implemented empirical ingestion

`resource/` is a staging area, not a production database. The explicit `python -m scripts.ingest_market_data` command currently validates and aggregates only `indian_tech_jobs_2026.csv` into provenance-bearing `market_sources` and `market_observations` tables. It records posting count, fresher-friendly share, median experience, disclosed-salary median (only when at least five values are disclosed), and work-mode shares. It rejects duplicate posting IDs, blank role names, and negative salary/experience values. Controlled role definitions are never overwritten.

The source's exact Kaggle version, license, and collection metadata remain unverified, so its provenance status is `partial`. The local `scraped_at` value, rather than the filename, is the only available collection-date signal.

The repository contains seed data only. No source URL, license/terms, supplied date, or raw third-party file is documented in the repository. The raw files mentioned by the seed-generator comment are outside the repository, so their contents and the calculation used for each derived salary cannot be independently reproduced here.

| Dataset | Source | License / terms | Rows | Date supplied | How used |
| --- | --- | --- | ---: | --- | --- |
| `data/seed/seed_roles.csv` | unknown | unknown | 29 | unknown | Seed role catalog; loaded into SQLite `roles` after ETL. |
| `data/seed/skill_taxonomy.csv` | unknown | unknown | 101 | unknown | Seed skill vocabulary; loaded into SQLite `skill_taxonomy` and read by the extractor. |
| `data/seed/career_transitions.csv` | not available in repo | unknown | not available in repo | unknown | Empty file; not used. |
| `data/seed/location_demand.csv` | not available in repo | unknown | not available in repo | unknown | Empty file; not used. |
| `data/seed/salary_ranges.csv` | not available in repo | unknown | not available in repo | unknown | Empty file; not used. |
| `data/seed/technology_trends.csv` | not available in repo | unknown | not available in repo | unknown | Empty file; not used. |

## Mechanical-role seed update

`scripts/generate_seed_dataset.py` says the entry-level salaries and skills for roles 25–29 are derived from supplied Indian job-market workbooks and listings; their names, URLs, licenses, dates, and raw files are not present in this repository. The script sets salary midpoints for those roles to 2.9, 2.4, 2.5, 3.2, and 2.5 LPA respectively, and supplies required/preferred skills from the generator.

For those five roles, `average_salary_lpa` and the stated skills are the only fields identified by the generator comment as derived. The generator hand-sets `market_demand_score`, `growth_score`, `competition_score`, `automation_risk_score`, and `preparation_months` (as well as the work-characteristic fields). These values are seed values, not live market measurements.

To reproduce generated seed records, run `python pipeline.py` only in a throwaway copy: it regenerates `data/seed/`, `data/processed/`, and `data/database/`. Reproducing the underlying third-party-derived values requires the missing raw files and transformation method; both are TBD.

| Local file(s) | Source | Intended Pathfinder use | Status / caution |
|---|---|---|---|
| `skills-2026-overall.csv`, `skills-2026-by-role.csv`, `ai-2026-by-seniority.csv` | [Hugging Face: Qarera skills dataset](https://huggingface.co/datasets/yash2111/most-in-demand-skills-2026) | Skill-demand evidence, role-skill dashboards, AI-demand analysis | CC BY 4.0; cite Qarera/Zenodo DOI; external benchmark, not automatically Indian-market evidence |
| `indian-job-market-dataset-2025.xlsx` | [Kaggle dataset](https://www.kaggle.com/datasets/shivamshrivastava21/indian-job-market-dataset-2025-2026) | Indian role, skill, salary, experience, and location aggregates | Record dataset version/download date and confirm license before publication |
| `Indian_Fresher_Salary_Skills_2025.csv` | [Kaggle dataset](https://www.kaggle.com/datasets/ankushnarwade/indian-fresher-salary-and-skill-trends-2025) | Fresher-oriented salary, skill, and offer analysis | Validate city/state and salary consistency before using as evidence |
| `job_market_india.csv` | [Kaggle dataset](https://www.kaggle.com/datasets/kapoorprakhar/india-job-market-and-salary-dataset) | Exploratory salary and location analysis | Missing salary values must stay missing; do not invent/impute them |
| `indian_tech_jobs_2026.csv` | [Kaggle dataset](https://www.kaggle.com/datasets/shree0910/india-tech-job-market-2026-23k-records) | Indian tech-role demand, skills, work mode, fresher opportunity | Data itself says it was scraped on 2025-06-10, so display that field rather than trusting the filename’s “2026” |
