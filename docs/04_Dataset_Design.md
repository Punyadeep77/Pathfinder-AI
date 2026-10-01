# Seed Roles Dataset Design

Purpose: Define the current `data/seed/seed_roles.csv` columns and their consumers.

`config/constants.py` requires all 30 columns. Scores validated by `DatasetValidator` must be 0–100; the other listed ranges below are observed current data, not extra validation rules. List columns are intended to use `|` as their delimiter.

| Column | Type / allowed values or current range | Engine or consumer |
| --- | --- | --- |
| `role_id` | integer, 1–29 | SQLite primary key; role model |
| `role_name`, `industry`, `domain`, `role_description` | text; 29, 2, 26, and 29 distinct values respectively | Role display; interest matching uses name/domain |
| `entry_level`, `portfolio_required`, `leadership_required` | text: `Yes` / `No` | Role model; portfolio is verdict evidence |
| `minimum_experience_years` | numeric, 0–3 | Reality Engine experience gap |
| `average_salary_lpa` | numeric, 2.4–18.5 | Reality Engine evidence/display |
| `market_demand_score`, `competition_score`, `growth_score`, `automation_risk_score` | integer score, validated 0–100; current ranges 68–92, 62–94, 68–98, 5–40 | Reality and Verdict Engines; final score |
| `preparation_months` | integer, 3–16 | Reality Engine timeline feasibility |
| `coding_intensity`, `mathematics_intensity`, `communication_intensity`, `work_life_balance` | integer, current ranges 1–5, 1–5, 3–5, 3–4 | Role model; coding drives a negative-preference conflict |
| `remote_opportunity` | text: `High` / `Medium` / `Low` | Role model only |
| `work_mode` | text: `Hybrid` / `Office` / `On-site` | Role model only |
| `travel_required`, `client_interaction`, `networking_required` | text: observed `No` / `Low` / `Medium`, `Low` / `Medium` / `High`, and `Low` / `Medium` / `High` | Reality Engine negative-preference conflicts |
| `shift_type` | text: `Day` | Reality Engine negative-preference conflicts |
| `required_skills`, `preferred_skills` | pipe-delimited text | Role model; required skills drive skill match and gaps |
| `recommended_certifications`, `future_growth_roles` | pipe-delimited text | Role model only |
| `role_characteristics` | pipe-delimited text (intended) | Role model; fallback negative-preference matching |

## Known issues

- `role_characteristics` has two representations: 21 rows use pipe-delimited text and 8 rows use Python-list text. `RecommendationService` parses the bracketed variant with `ast.literal_eval`; this conflicts with the intended one-format rule.
- The constants define `YES_NO_VALUES` but the validator does not enforce it. Other categorical fields also have no validator-enforced vocabulary.
- `recommended_certifications` and `preferred_skills` can contain a single item without a delimiter; this is valid as a one-item list.
