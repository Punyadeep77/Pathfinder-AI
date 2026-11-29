# Pathfinder AI — Database Design

Purpose: Describe the SQLite schema created by `src/database/schema.py` and populated by `src/database/loader.py`.

`pipeline.py` creates these tables if absent. The loader deletes and reloads `roles` from `data/processed/seed_roles_clean.csv` and `skill_taxonomy` from `data/seed/skill_taxonomy.csv`; it does not load user-oriented tables.

## Implemented tables

| Table | Columns and types | Relationships / use |
| --- | --- | --- |
| `users` | `user_id INTEGER PRIMARY KEY AUTOINCREMENT`, `name TEXT NOT NULL`, `education TEXT`, `branch TEXT`, `current_year TEXT`, `cgpa REAL`, `experience_years REAL`, `timeline_months INTEGER`, `learning_hours_week INTEGER`, `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | Parent for persisted user skills, preferences, and verdicts. |
| `user_skills` | `skill_id INTEGER PRIMARY KEY AUTOINCREMENT`, `user_id INTEGER`, `skill_name TEXT`, `proficiency TEXT` | `user_id` foreign key to `users(user_id)`. |
| `user_preferences` | `preference_id INTEGER PRIMARY KEY AUTOINCREMENT`, `user_id INTEGER`, `preference_type TEXT`, `preference_value TEXT` | `user_id` foreign key to `users(user_id)`. |
| `roles` | `role_id INTEGER PRIMARY KEY`; text: `role_name`, `industry`, `domain`, `role_description`, `entry_level`, `work_mode`, `travel_required`, `client_interaction`, `leadership_required`, `networking_required`, `shift_type`, `remote_opportunity`, `required_skills`, `preferred_skills`, `recommended_certifications`, `portfolio_required`, `future_growth_roles`, `role_characteristics`; numeric: `minimum_experience_years REAL`, `average_salary_lpa REAL`, and `market_demand_score`, `competition_score`, `growth_score`, `automation_risk_score`, `preparation_months`, `coding_intensity`, `mathematics_intensity`, `communication_intensity`, `work_life_balance` as `INTEGER` | Seed role catalog used by `RecommendationService`. List-like fields use pipe-delimited `TEXT`; the preprocessor migrates legacy bracketed values. |
| `skill_taxonomy` | `skill_id INTEGER PRIMARY KEY`, `skill_name TEXT`, `category TEXT`, `subcategory TEXT`, `description TEXT`, `importance_level TEXT`, `is_active TEXT` | Seed vocabulary used for skill extraction and lookup. |
| `career_verdicts` | `verdict_id INTEGER PRIMARY KEY AUTOINCREMENT`, `user_id INTEGER`, `role_id INTEGER`, `skill_match INTEGER`, `timeline_match INTEGER`, `final_score INTEGER`, `verdict TEXT`, `reasons TEXT`, `risks TEXT`, `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | `user_id` foreign key to `users`; `role_id` foreign key to `roles`. |

Foreign-key declarations exist in the schema. The connection setup does not explicitly enable SQLite foreign-key enforcement.

## Planned or unimplemented tables

No additional table is defined in the current schema. The former `role_skill_map` proposal is archived in [database_design_mvp.md](archive/database_design_mvp.md) and is not implemented; role skills are currently stored in pipe-delimited `roles` text columns. Persistence writes for users, user skills, preferences, and verdicts are also not implemented in current services.
