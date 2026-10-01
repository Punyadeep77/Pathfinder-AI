# Skill Taxonomy Design

Purpose: Describe the current vocabulary used to detect user skills.

`data/seed/skill_taxonomy.csv` contains 101 active skills. Categories and counts are: Big Data 10, Cloud 10, Data Analysis 5, Data Science 3, Database 5, Deep Learning 10, Deployment 5, Infrastructure 1, MLOps 1, Machine Learning 10, Mathematics 5, Mechanical Engineering 10, Operating System 2, Professional Skills 10, Programming 5, Statistics 2, Version Control 2, and Visualization 5.

## Naming and matching

The CSV `skill_name` is the canonical spelling. `ContextExtractor` reads every canonical name and searches the user's text case-insensitively with word boundaries. A match is stored under the CSV spelling. `CareerIdentity.has_skill` then requires exact case-sensitive equality with the role's required skill; proficiency does not affect matching or scoring.

The extractor assigns `Expert`, `Advanced`, `Intermediate`, `Beginner`, or `Unknown` by looking for nearby phrases. The taxonomy's `importance_level` values are `Core`, `Important`, and `Optional`; all current rows have `is_active` set to `Yes`.

## Adding a skill

Add a row to `scripts/generate_skill_taxonomy.py` with a unique integer `skill_id`, canonical `skill_name`, category, subcategory, description, importance level, and active flag. Regenerate only in a throwaway copy with `python pipeline.py`, then confirm the generated CSV has the expected row and relevant role skill names use the identical canonical spelling.

## Known limitations

- Commonly stated skills not present in the taxonomy are not extracted.
- There is no alias, synonym, family, stemming, or fuzzy matching. A non-canonical spelling is not normalized to the taxonomy name.
- Proficiency is extracted but ignored by the current role-match calculation.
