"""Validated, reviewed mapping of empirical market postings into stable evidence."""

from dataclasses import dataclass, replace
from pathlib import Path
import re
import sqlite3
import pandas as pd
from config.role_aliases import CONTEXTUAL_ROLE_RULES, ROLE_ALIASES
from src.exceptions.pipeline_exceptions import ETLError

TECH_REQUIRED_COLUMNS = {"job_id", "job_title", "experience_min_yrs", "skills_required", "salary_disclosed", "salary_midpoint_lpa", "work_mode", "scraped_at"}
VALID_WORK_MODES = {"on-site", "hybrid", "remote"}
SENIORITY_PREFIXES = {"senior", "sr", "lead", "junior", "jr", "associate", "principal", "intern"}
STACK_PREFIXES = {"azure", "aws", "gcp", "big data", "snowflake", "cloud"}
QUALIFIER_REPLACEMENTS = {"big data": "data"}


def normalize_market_title(title: str) -> str:
    """Safe lexical normalization; no semantic/fuzzy inference occurs here."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#]+", " ", str(title).casefold())).strip()


def reviewed_title_variant(title: str) -> str:
    """Remove reviewed lexical title qualifiers before exact alias matching."""
    normalized = normalize_market_title(title)
    words = normalized.split()
    while words and words[0] in SENIORITY_PREFIXES:
        words.pop(0)
    candidate = " ".join(words)
    for qualifier in sorted(STACK_PREFIXES, key=len, reverse=True):
        if candidate == qualifier:
            return candidate
        if candidate.startswith(f"{qualifier} "):
            remainder = candidate[len(qualifier):].strip()
            candidate = f"{QUALIFIER_REPLACEMENTS.get(qualifier, '')} {remainder}".strip()
            break
    return candidate


def reviewed_title_mapping(title: str, candidates: dict[str, tuple[int, str, float]]):
    """Map a title containing a reviewed canonical phrase, longest phrase first.

    This remains lexical matching: no model or fuzzy inference is used, and each
    phrase originates from a canonical role name or reviewed alias.
    """
    variant = reviewed_title_variant(title)
    direct = candidates.get(variant)
    if direct is not None:
        return direct
    for phrase in sorted(candidates, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", variant):
            return candidates[phrase]
    return None


def reviewed_contextual_mapping(row, role_ids: dict[str, int]):
    """Map generic titles only when all reviewed source-field conditions agree."""
    category = getattr(row, "role_category", None)
    skill_domain = getattr(row, "skill_domain", None)
    if category is None or skill_domain is None:
        return None
    rule = CONTEXTUAL_ROLE_RULES.get(str(category).strip())
    if rule is None or str(skill_domain).strip() not in rule["domains"]:
        return None
    normalized_skills = normalize_market_title(row.skills_required)
    if not any(re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", normalized_skills) for skill in rule["skills"]):
        return None
    role_id = role_ids.get(rule["canonical"])
    return (role_id, "reviewed_contextual", 0.80) if role_id is not None else None


@dataclass(frozen=True)
class MarketSource:
    source_id: str; source_name: str; source_url: str; dataset_version: str; geography: str
    collection_date: str | None = None
    license_notes: str = "Unknown; verify before publication."


@dataclass(frozen=True)
class MappingCoverage:
    total_rows: int; mapped_rows: int; unmapped_rows: int
    unique_titles: int; mapped_unique_titles: int; unmapped_unique_titles: int
    @property
    def percent(self) -> float:
        return round(self.mapped_rows / self.total_rows * 100, 2) if self.total_rows else 0.0


class TechMarketPipeline:
    def __init__(self, input_file: Path, source: MarketSource):
        self.input_file, self.source = Path(input_file), source
        self.last_coverage: MappingCoverage | None = None
        self.last_top_unmapped_titles: list[tuple[str, int]] = []

    def extract_and_validate(self) -> pd.DataFrame:
        if not self.input_file.exists():
            raise ETLError(f"Market data file does not exist: {self.input_file}")
        data = pd.read_csv(self.input_file)
        missing = TECH_REQUIRED_COLUMNS - set(data.columns)
        if missing: raise ETLError(f"Tech market dataset is missing required columns: {sorted(missing)}")
        if data["job_id"].isna().any() or data["job_id"].duplicated().any(): raise ETLError("Market dataset contains missing or duplicate job_id values.")
        for field in ("job_title", "skills_required", "scraped_at"):
            if data[field].isna().any() or not data[field].astype(str).str.strip().all(): raise ETLError(f"Market dataset contains missing or blank {field} values.")
        experience, salary = pd.to_numeric(data["experience_min_yrs"], errors="coerce"), pd.to_numeric(data["salary_midpoint_lpa"], errors="coerce")
        if experience.isna().any() or (experience < 0).any(): raise ETLError("Market dataset contains invalid experience_min_yrs values.")
        if salary.isna().any() or (salary < 0).any(): raise ETLError("Market dataset contains invalid salary_midpoint_lpa values.")
        if (~data["work_mode"].astype(str).str.casefold().str.strip().isin(VALID_WORK_MODES)).any(): raise ETLError("Market dataset contains unsupported work_mode values.")
        if data["skills_required"].astype(str).map(lambda value: not any(part.strip() for part in value.split(","))).any(): raise ETLError("Market dataset contains malformed skills_required lists.")
        try: dates = pd.to_datetime(data["scraped_at"], errors="raise")
        except (TypeError, ValueError) as error: raise ETLError("Market dataset contains invalid scraped_at values.") from error
        data = data.copy(); data["experience_min_yrs"], data["salary_midpoint_lpa"], data["scraped_at"] = experience, salary, dates.dt.date.astype(str)
        data["normalized_raw_title"] = data["job_title"].map(normalize_market_title)
        return data

    def extract_with_rejections(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Keep valid rows and record exact rejection reasons for the staged run."""
        if not self.input_file.exists():
            raise ETLError(f"Market data file does not exist: {self.input_file}")
        data = pd.read_csv(self.input_file)
        missing = TECH_REQUIRED_COLUMNS - set(data.columns)
        if missing:
            raise ETLError(f"Tech market dataset is missing required columns: {sorted(missing)}")
        rejected = []
        valid_rows = []
        seen_ids = set()
        for row in data.to_dict("records"):
            reasons = []
            job_id = row.get("job_id")
            if pd.isna(job_id) or job_id in seen_ids:
                reasons.append("missing_or_duplicate_job_id")
            else:
                seen_ids.add(job_id)
            if not str(row.get("job_title", "")).strip(): reasons.append("blank_job_title")
            skills = str(row.get("skills_required", "")).strip()
            if not skills or not any(part.strip() for part in skills.split(",")): reasons.append("malformed_skills_required")
            try:
                if float(row.get("experience_min_yrs")) < 0: reasons.append("invalid_experience_min_yrs")
            except (TypeError, ValueError): reasons.append("invalid_experience_min_yrs")
            try:
                if float(row.get("salary_midpoint_lpa")) < 0: reasons.append("invalid_salary_midpoint_lpa")
            except (TypeError, ValueError): reasons.append("invalid_salary_midpoint_lpa")
            if str(row.get("work_mode", "")).casefold().strip() not in VALID_WORK_MODES: reasons.append("unsupported_work_mode")
            try: pd.to_datetime(row.get("scraped_at"), errors="raise")
            except (TypeError, ValueError): reasons.append("invalid_scraped_at")
            if reasons:
                rejected.append({"job_id": job_id, "rejection_reason": "|".join(reasons)})
            else:
                valid_rows.append(row)
        if not valid_rows:
            raise ETLError("Market dataset has no valid rows after validation.")
        valid = pd.DataFrame(valid_rows)
        valid["experience_min_yrs"] = pd.to_numeric(valid["experience_min_yrs"])
        valid["salary_midpoint_lpa"] = pd.to_numeric(valid["salary_midpoint_lpa"])
        valid["scraped_at"] = pd.to_datetime(valid["scraped_at"]).dt.date.astype(str)
        valid["normalized_raw_title"] = valid["job_title"].map(normalize_market_title)
        return valid, pd.DataFrame(rejected, columns=["job_id", "rejection_reason"])

    def _approved_mappings(self, connection: sqlite3.Connection) -> dict[str, tuple[int, str, float]]:
        rows = connection.execute("SELECT normalized_raw_title, canonical_role_id, mapping_method, confidence FROM market_role_mapping WHERE source_id=? AND dataset_version=? AND review_status='approved'", (self.source.source_id, self.source.dataset_version)).fetchall()
        return {row[0]: (row[1], row[2], row[3]) for row in rows}

    def seed_reviewed_mappings(self, connection: sqlite3.Connection) -> None:
        roles = connection.execute("SELECT role_id, role_name FROM roles").fetchall(); by_name = {name: role_id for role_id, name in roles}
        candidates = {normalize_market_title(name): (name, "exact", 1.0) for name in by_name}
        candidates.update({normalize_market_title(alias): (canonical, "manual_alias", 0.95) for alias, canonical in ROLE_ALIASES.items()})
        for normalized, (canonical, method, confidence) in candidates.items():
            if canonical in by_name:
                connection.execute("""INSERT INTO market_role_mapping (source_id, raw_role_title, normalized_raw_title, canonical_role_id, mapping_method, confidence, review_status, dataset_version)
                VALUES (?, ?, ?, ?, ?, ?, 'approved', ?) ON CONFLICT(source_id, normalized_raw_title, dataset_version) DO NOTHING""", (self.source.source_id, normalized, normalized, by_name[canonical], method, confidence, self.source.dataset_version))

    def map_roles(self, data: pd.DataFrame, connection: sqlite3.Connection) -> pd.DataFrame:
        self.seed_reviewed_mappings(connection)
        mappings = self._approved_mappings(connection)
        names = dict(connection.execute("SELECT role_id, role_name FROM roles").fetchall())
        canonical = {normalize_market_title(name): (role_id, "exact", 1.0) for role_id, name in names.items()}
        aliases = {
            normalize_market_title(alias): (next((role_id for role_id, name in names.items() if name == role), None), "manual_alias", 0.95)
            for alias, role in ROLE_ALIASES.items()
        }
        candidates = canonical.copy()
        for alias, mapping in aliases.items():
            candidates.setdefault(alias, mapping)

        def mapping_for(row):
            item = mappings.get(row.normalized_raw_title)
            if isinstance(item, tuple):
                return item
            variant = reviewed_title_variant(row.job_title)
            item = reviewed_title_mapping(row.job_title, candidates)
            if isinstance(item, tuple) and item[0] is not None:
                role_id, method, confidence = item
                if variant != row.normalized_raw_title:
                    return role_id, "manual_alias", 0.95
                return role_id, method, confidence
            return reviewed_contextual_mapping(row, {name: role_id for role_id, name in names.items()})

        mapped = data.copy()
        mapped["mapping"] = mapped.apply(mapping_for, axis=1)
        mapped["canonical_role_id"] = mapped["mapping"].map(lambda item: item[0] if isinstance(item, tuple) else None)
        mapped["mapping_method"] = mapped["mapping"].map(lambda item: item[1] if isinstance(item, tuple) else None)
        mapped["mapping_confidence"] = mapped["mapping"].map(lambda item: item[2] if isinstance(item, tuple) else None)
        mapped["canonical_role_name"] = mapped["canonical_role_id"].map(names)
        reviewed = mapped.dropna(subset=["canonical_role_id"]).drop_duplicates("normalized_raw_title")
        connection.executemany(
            """INSERT INTO market_role_mapping
            (source_id, raw_role_title, normalized_raw_title, canonical_role_id,
             mapping_method, confidence, review_status, dataset_version)
            VALUES (?, ?, ?, ?, ?, ?, 'approved', ?)
            ON CONFLICT(source_id, normalized_raw_title, dataset_version) DO NOTHING""",
            [
                (self.source.source_id, row.job_title, row.normalized_raw_title,
                 int(row.canonical_role_id), row.mapping_method, float(row.mapping_confidence),
                 self.source.dataset_version)
                for row in reviewed.itertuples(index=False)
            ],
        )
        unique = mapped["normalized_raw_title"].nunique(); mapped_unique = mapped.loc[mapped["canonical_role_id"].notna(), "normalized_raw_title"].nunique()
        self.last_coverage = MappingCoverage(len(mapped), int(mapped["canonical_role_id"].notna().sum()), int(mapped["canonical_role_id"].isna().sum()), unique, mapped_unique, unique-mapped_unique)
        self.last_top_unmapped_titles = [
            (str(title), int(count))
            for title, count in mapped.loc[mapped["canonical_role_id"].isna(), "job_title"].value_counts().head(20).items()
        ]
        return mapped

    def aggregate(self, mapped: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for role, group in mapped.dropna(subset=["canonical_role_name"]).groupby("canonical_role_name", sort=True):
            disclosed = group[group["salary_disclosed"].astype(bool) & (group["salary_midpoint_lpa"] > 0)]
            rows.extend([(role, "posting_count", float(len(group))), (role, "fresher_friendly_pct", round(float((group["experience_min_yrs"] <= 1).mean()*100), 2)), (role, "median_experience_years", float(group["experience_min_yrs"].median()))])
            if len(disclosed) >= 5: rows.append((role, "median_salary_lpa", round(float(disclosed["salary_midpoint_lpa"].median()), 2)))
            for mode, count in group["work_mode"].value_counts().items(): rows.append((role, f"work_mode_{mode.casefold().replace(' ', '_')}_pct", round(count/len(group)*100, 2)))
        return pd.DataFrame(rows, columns=["role_name", "metric", "value"])

    def load(self, connection: sqlite3.Connection, observations: pd.DataFrame, sample_size: int,
             rejected_rows: int = 0) -> None:
        date = self.source.collection_date
        connection.execute("""INSERT INTO market_sources (source_id, source_name, source_url, collection_date, dataset_version, geography, sample_size, license_notes, provenance_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'partial') ON CONFLICT(source_id) DO UPDATE SET source_name=excluded.source_name, source_url=excluded.source_url, collection_date=excluded.collection_date, dataset_version=excluded.dataset_version, geography=excluded.geography, sample_size=excluded.sample_size, license_notes=excluded.license_notes""", (self.source.source_id, self.source.source_name, self.source.source_url, date, self.source.dataset_version, self.source.geography, sample_size, self.source.license_notes))
        connection.execute("DELETE FROM market_observations WHERE source_id=?", (self.source.source_id,))
        connection.executemany("INSERT INTO market_observations (role_name, source_id, metric, value, geography, collected_at, dataset_version, sample_size) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [(row.role_name, self.source.source_id, row.metric, row.value, self.source.geography, date, self.source.dataset_version, sample_size) for row in observations.itertuples(index=False)])
        coverage = self.last_coverage
        connection.execute("INSERT INTO market_ingestion_runs (source_id, dataset_version, accepted_rows, rejected_rows, mapped_rows, unmapped_rows, validation_status) VALUES (?, ?, ?, ?, ?, ?, 'accepted')", (self.source.source_id, self.source.dataset_version, sample_size, rejected_rows, coverage.mapped_rows, coverage.unmapped_rows))
        connection.commit()

    def run(self, connection: sqlite3.Connection) -> int:
        data = self.extract_and_validate()
        dates = sorted(data["scraped_at"].unique())
        collection_date = dates[0] if len(dates) == 1 else f"{dates[0]} to {dates[-1]}"
        self.source = replace(self.source, collection_date=collection_date)
        mapped = self.map_roles(data, connection); observations = self.aggregate(mapped); self.load(connection, observations, len(data)); return len(observations)
