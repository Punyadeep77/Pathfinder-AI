# Seed Roles Dataset

Purpose: Describe the current role seed catalog and how it is generated.

`data/seed/seed_roles.csv` contains 29 roles: 24 in Information Technology and 5 in Manufacturing and Engineering. It has 26 domains; the five manufacturing/engineering rows cover Mechanical Engineering (2), Manufacturing Engineering, Quality Engineering, and Maintenance Engineering.

`scripts/generate_seed_dataset.py` constructs all rows and writes the CSV. `pipeline.py` runs that generator, validates/preprocesses the result, creates SQLite tables, and imports processed roles. The repository does not contain a scraper or live-source loader.

Rows 1–24 are hand-authored seed records in the generator. For rows 25–29, the generator states that entry-level salary bands and skills are derived from supplied Indian job-market workbooks and listings; the source material is outside the repository. Their demand, growth, competition, automation, preparation, and work-characteristic values are hand-set seed values. See [MARKET_DATA.md](MARKET_DATA.md) for provenance limits.

Validation requires the 30 columns in `config/constants.py`, unique `role_id`, numeric conversion for numeric columns, and 0–100 bounds for the four market/risk score columns. It does not validate all categorical values, list formats, or value ranges beyond those score columns.
