"""Clean data ingestion and feature unification for Machine Learning models."""

from pathlib import Path
import re
from typing import Optional
import pandas as pd

from config.logging_config import get_logger
from config.role_aliases import ROLE_ALIASES
from config.settings import BASE_DIR, PROCESSED_DATA_DIR
from src.exceptions.pipeline_exceptions import ETLError

logger = get_logger(__name__)

DEFAULT_TECH_JOBS_FILE = BASE_DIR / "resource" / "indian_tech_jobs_2026.csv"
# The supplied file uses the singular ``Fresher`` spelling.  Keep the earlier
# plural spelling accepted as a compatibility alias rather than requiring a
# rename of a source dataset.
FRESHER_DATASET_FILENAMES = (
    "Indian_Fresher_Salary_Skills_2025.csv",
    "Indian_Freshers_Salary_Skills_2025.csv",
)
DEFAULT_FRESHER_JOBS_FILE = BASE_DIR / "resource" / FRESHER_DATASET_FILENAMES[0]
PROCESSED_SALARY_FEATURES_FILE = PROCESSED_DATA_DIR / "market_salary_features.csv"

CITY_ALIASES = {
    "bengaluru": "Bangalore",
    "bangalore": "Bangalore",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
    "mumbai": "Mumbai",
    "delhi": "Delhi NCR",
    "new delhi": "Delhi NCR",
    "noida": "Delhi NCR",
    "gurgaon": "Delhi NCR",
    "gurugram": "Delhi NCR",
    "chennai": "Chennai",
    "kolkata": "Kolkata",
    "ahmedabad": "Ahmedabad",
    "remote": "Remote",
}


def clean_skills_text(skills_str: str) -> str:
    """Normalize skill strings into sorted, unique comma-separated tokens."""
    if not isinstance(skills_str, str) or not skills_str.strip():
        return ""
    # Split on commas, semicolons, pipes, slashes
    tokens = re.split(r"[,;|/]", skills_str)
    cleaned = []
    for token in tokens:
        token = re.sub(r"\s+", " ", token).strip().lower()
        if token and len(token) > 1 and token not in ("not available", "n/a", "none"):
            cleaned.append(token)
    return ", ".join(sorted(set(cleaned)))


def normalize_city(city_str: str) -> str:
    """Normalize city string to recognized metro hubs or Other."""
    if not isinstance(city_str, str) or not city_str.strip():
        return "Other"
    lowered = city_str.strip().lower()
    for alias, canonical in CITY_ALIASES.items():
        if alias in lowered:
            return canonical
    return "Other"


def normalize_role(role_str: str) -> str:
    """Normalize raw role title or category to canonical role name."""
    if not isinstance(role_str, str) or not role_str.strip():
        return "Other"
    lowered = re.sub(r"\s+", " ", role_str).strip().lower()
    return ROLE_ALIASES.get(lowered, role_str.strip())


def resolve_fresher_jobs_path(file_path: Path) -> Path:
    """Resolve the reviewed singular/plural fresher filename without guessing paths."""
    if file_path.exists():
        return file_path
    if file_path.name not in FRESHER_DATASET_FILENAMES:
        return file_path
    for filename in FRESHER_DATASET_FILENAMES:
        candidate = file_path.with_name(filename)
        if candidate.exists():
            logger.info("Using fresher salary source filename %s", candidate.name)
            return candidate
    return file_path


def load_tech_jobs(file_path: Path) -> pd.DataFrame:
    """Load, validate, and extract salary features from tech job postings."""
    if not file_path.exists():
        raise ETLError(f"Tech jobs dataset not found at: {file_path}")

    df = pd.read_csv(file_path)
    required_cols = {"job_id", "salary_disclosed", "salary_midpoint_lpa", "experience_min_yrs", "experience_max_yrs", "role_category", "skills_required", "primary_city"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ETLError(f"Tech jobs file missing columns: {sorted(missing)}")

    # Filter disclosed salaries within sensible bounds (0.5 LPA to 150 LPA)
    disclosed = df[df["salary_disclosed"] == True].copy()
    valid = disclosed[
        (disclosed["salary_midpoint_lpa"] >= 0.5) &
        (disclosed["salary_midpoint_lpa"] <= 150.0)
    ].copy()

    exp_years = (
        (valid["experience_min_yrs"].fillna(0.0) + valid["experience_max_yrs"].fillna(0.0)) / 2.0
    ).clip(lower=0.0)

    clean_skills = valid["skills_required"].apply(clean_skills_text)
    valid_mask = clean_skills != ""

    records = pd.DataFrame({
        "role_name": valid.loc[valid_mask, "role_category"].apply(normalize_role),
        "experience_years": exp_years[valid_mask].astype(float),
        "city": valid.loc[valid_mask, "primary_city"].apply(normalize_city),
        "skills_text": clean_skills[valid_mask],
        "salary_lpa": valid.loc[valid_mask, "salary_midpoint_lpa"].astype(float),
        "source": "indian_tech_jobs_2026",
    })
    logger.info(f"Loaded {len(records)} valid salary records from {file_path.name}")
    return records


def load_fresher_jobs(file_path: Path) -> pd.DataFrame:
    """Load, validate, and extract salary features from fresher salary dataset."""
    file_path = resolve_fresher_jobs_path(file_path)
    if not file_path.exists():
        raise ETLError(f"Fresher jobs dataset not found at: {file_path}")

    df = pd.read_csv(file_path)
    required_cols = {"job_id", "role", "city", "skills", "primary_skill", "experience_required", "salary_lpa"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ETLError(f"Fresher jobs file missing columns: {sorted(missing)}")

    valid = df[
        (df["salary_lpa"] >= 0.5) &
        (df["salary_lpa"] <= 150.0)
    ].copy()

    raw_skills = (valid["skills"].fillna("") + ", " + valid["primary_skill"].fillna("")).str.strip(", ")
    clean_skills = raw_skills.apply(clean_skills_text)
    valid_mask = clean_skills != ""

    # Fresher data uses its own ``role`` field, so apply the same reviewed
    # lexical alias table used for market-posting role categories before the
    # two sources are combined.
    normalized_roles = valid["role"].apply(normalize_role)
    records = pd.DataFrame({
        "role_name": normalized_roles[valid_mask],
        "experience_years": valid.loc[valid_mask, "experience_required"].fillna(0.0).astype(float),
        "city": valid.loc[valid_mask, "city"].apply(normalize_city),
        "skills_text": clean_skills[valid_mask],
        "salary_lpa": valid.loc[valid_mask, "salary_lpa"].astype(float),
        "source": "indian_fresher_salary_2025",
    })
    logger.info(f"Loaded {len(records)} valid salary records from {file_path.name}")
    return records


def prepare_salary_features(
    tech_jobs_path: Path = DEFAULT_TECH_JOBS_FILE,
    fresher_jobs_path: Path = DEFAULT_FRESHER_JOBS_FILE,
    output_path: Optional[Path] = PROCESSED_SALARY_FEATURES_FILE,
) -> pd.DataFrame:
    """Combine, validate, and persist the unified ML training features."""
    tech_df = load_tech_jobs(tech_jobs_path)
    fresher_df = load_fresher_jobs(fresher_jobs_path)

    combined = pd.concat([tech_df, fresher_df], ignore_index=True)
    if combined.empty:
        raise ETLError("Combined salary dataset is empty after feature extraction.")

    # Drop any remaining nulls in core modeling columns
    combined = combined.dropna(subset=["role_name", "experience_years", "salary_lpa", "skills_text"]).reset_index(drop=True)
    duplicate_rows = int(combined.duplicated().sum())
    combined = combined.drop_duplicates().reset_index(drop=True)
    winsor_limit = float(combined["salary_lpa"].quantile(0.99))
    combined["salary_lpa"] = combined["salary_lpa"].clip(upper=winsor_limit)
    combined.attrs["preparation_report"] = {
        "duplicates_removed": duplicate_rows,
        "salary_outlier_cap_lpa": 150.0,
        "salary_winsorization_upper_lpa": round(winsor_limit, 2),
    }
    logger.info(
        "Prepared %s salary rows after removing %s exact duplicates; "
        "salary values are winsorized at the 99th percentile (%.2f LPA).",
        len(combined), duplicate_rows, winsor_limit,
    )

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        combined.to_csv(output_path, index=False)
        logger.info(f"Saved {len(combined)} clean feature rows to {output_path}")

    return combined
