from pathlib import Path

import pandas as pd
import pytest

from src.engines.skill_normalization import SkillNormalizer
from src.exceptions.validation_exceptions import InvalidDataError
from src.utils.data_preprocessor import DataPreprocessor
from src.utils.etl_pipeline import ETLPipeline
from src.utils.validators import DatasetValidator


ROOT = Path(__file__).resolve().parents[1]


def seed_roles():
    return pd.read_csv(ROOT / "data" / "seed" / "seed_roles.csv")


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        ("required_skills", "", "required_skills must be non-empty"),
        ("preparation_months", 0, "preparation_months must be greater than zero"),
        ("coding_intensity", 6, "coding_intensity must be within the range 1-5"),
        ("entry_level", "Maybe", "entry_level must contain only Yes or No"),
        ("portfolio_required", "Maybe", "portfolio_required must contain only Yes or No"),
    ],
)
def test_role_validator_rejects_invalid_required_fields(column, value, message):
    roles = seed_roles().iloc[[0]].copy()
    roles.loc[:, column] = value

    with pytest.raises(InvalidDataError, match=message):
        DatasetValidator(roles).validate()


def test_role_validator_requires_taxonomy_skills_case_insensitively():
    valid = seed_roles().iloc[[0]].copy()
    valid.loc[:, "required_skills"] = "python|sql|excel"
    assert DatasetValidator(valid).validate()

    invalid = valid.copy()
    invalid.loc[:, "preferred_skills"] = "Unknown Skill"
    with pytest.raises(InvalidDataError, match="Role skills missing from skill taxonomy"):
        DatasetValidator(invalid).validate()


def test_role_characteristics_are_canonical_and_legacy_values_are_migrated():
    assert not seed_roles()["role_characteristics"].astype(str).str.startswith("[").any()

    legacy = pd.DataFrame({"role_characteristics": ["['Analytical', 'Research-oriented']"]})
    assert DataPreprocessor(legacy).process().loc[0, "role_characteristics"] == "Analytical|Research-oriented"
    assert ETLPipeline("unused.csv", "unused.csv").transform(legacy).loc[0, "role_characteristics"] == "Analytical|Research-oriented"


def test_role_validator_rejects_duplicate_role_characteristics():
    roles = seed_roles().iloc[:2].copy()
    roles.loc[roles.index[1], "role_characteristics"] = roles.iloc[0]["role_characteristics"]

    with pytest.raises(InvalidDataError, match="Duplicate role_characteristics values found"):
        DatasetValidator(roles).validate()


def test_skill_aliases_normalize_equally_for_roles_and_profiles():
    normalizer = SkillNormalizer()
    for first, second in [
        ("MS Excel", "Excel"),
        ("Microsoft Excel", "Excel"),
        ("scikit-learn", "sklearn"),
        ("scikit learn", "sklearn"),
        ("PowerBI", "Power BI"),
        ("JS", "JavaScript"),
        ("Postgres", "PostgreSQL"),
    ]:
        assert normalizer.same_skill(first, second)


def test_mechanical_seed_market_values_are_differentiated():
    mechanical = seed_roles().tail(5)
    for column in ("competition_score", "growth_score", "automation_risk_score"):
        assert mechanical[column].nunique() > 1
