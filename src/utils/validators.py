import pandas as pd
from pathlib import Path

from config.logging_config import get_logger

from src.exceptions.validation_exceptions import (
    MissingColumnError,
    InvalidDataError,
)

from config.constants import (
    REQUIRED_ROLE_COLUMNS,
    NUMERIC_COLUMNS,
    MIN_SCORE,
    MAX_SCORE,
)

logger = get_logger(__name__)

class DatasetValidator:
    """
    Validates datasets before they enter the
    Pathfinder preprocessing pipeline.
    """
    def __init__(self, dataframe: pd.DataFrame):
        self.dataframe = dataframe

    def validate_required_columns(self):
        missing_columns = []
        for column in REQUIRED_ROLE_COLUMNS:
            if column not in self.dataframe.columns:
                missing_columns.append(column)
        if missing_columns:
            raise MissingColumnError(f"Missing columns: {missing_columns}")
        return True

    def validate_duplicate_role_ids(self):
        duplicates = self.dataframe[self.dataframe["role_id"].duplicated()]
        if not duplicates.empty:
            raise InvalidDataError("Duplicate role_id values found.")
        return True

    def validate_unique_role_names(self):
        duplicates = self.dataframe[self.dataframe["role_name"].astype(str).str.casefold().duplicated()]
        if not duplicates.empty:
            raise InvalidDataError("Duplicate role_name values found.")
        return True

    def validate_unique_role_characteristics(self):
        characteristics = (
            self.dataframe["role_characteristics"].astype(str).str.strip().str.casefold()
        )
        if characteristics.duplicated().any():
            raise InvalidDataError("Duplicate role_characteristics values found.")
        return True

    def validate_numeric_columns(self):
        for column in NUMERIC_COLUMNS:
            try:
                values = pd.to_numeric(self.dataframe[column], errors="raise")
            except Exception as e:
                raise InvalidDataError(f"Invalid numeric values in '{column}'.") from e
            if values.isna().any():
                raise InvalidDataError(f"Invalid numeric values in '{column}'.")
        return True

    def validate_scores(self):
        score_columns = [
            "market_demand_score",
            "competition_score",
            "growth_score",
            "automation_risk_score"
        ]

        for column in score_columns:
            if ((self.dataframe[column] < MIN_SCORE) 
                |
                (self.dataframe[column] > MAX_SCORE)).any():
                
                raise InvalidDataError(f"Invalid score range in '{column}'. "f"Allowed range: {MIN_SCORE}-{MAX_SCORE}")
        return True

    def validate_role_fields(self):
        preparation = pd.to_numeric(self.dataframe["preparation_months"], errors="coerce")
        if preparation.isna().any() or (preparation <= 0).any():
            raise InvalidDataError("preparation_months must be greater than zero.")
        for column in ("coding_intensity", "mathematics_intensity", "communication_intensity", "work_life_balance"):
            values = pd.to_numeric(self.dataframe[column], errors="coerce")
            if values.isna().any() or ((values < 1) | (values > 5)).any():
                raise InvalidDataError(f"{column} must be within the range 1-5.")
        for column in ("entry_level", "portfolio_required"):
            if not self.dataframe[column].astype(str).str.strip().isin({"Yes", "No"}).all():
                raise InvalidDataError(f"{column} must contain only Yes or No.")
        if self.dataframe["required_skills"].isna().any() or not self.dataframe["required_skills"].astype(str).str.strip().all():
            raise InvalidDataError("required_skills must be non-empty.")
        return True

    def validate_role_skills_in_taxonomy(self):
        taxonomy_file = Path(__file__).resolve().parents[2] / "data" / "seed" / "skill_taxonomy.csv"
        if not taxonomy_file.exists():
            raise InvalidDataError("Skill taxonomy is required to validate role skills.")
        taxonomy = pd.read_csv(taxonomy_file)
        known = {str(skill).strip().casefold() for skill in taxonomy["skill_name"].dropna()}
        unknown = set()
        for column in ("required_skills", "preferred_skills"):
            for value in self.dataframe[column].dropna():
                unknown.update(
                    skill.strip() for skill in str(value).split("|")
                    if skill.strip() and skill.strip().casefold() not in known
                )
        if unknown:
            raise InvalidDataError(f"Role skills missing from skill taxonomy: {sorted(unknown)}")
        return True
    
    def validate(self):
        self.validate_required_columns()
        self.validate_duplicate_role_ids()
        self.validate_unique_role_names()
        self.validate_unique_role_characteristics()
        self.validate_numeric_columns()
        self.validate_scores()
        self.validate_role_fields()
        self.validate_role_skills_in_taxonomy()
        logger.info("Dataset validation successful.")
        return True
