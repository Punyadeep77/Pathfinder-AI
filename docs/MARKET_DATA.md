# Pathfinder AI — Market Data

Purpose: Record provenance and limits for datasets used by the current seed data.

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
