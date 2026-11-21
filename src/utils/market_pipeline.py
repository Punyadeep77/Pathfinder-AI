"""Validated, reviewed mapping of empirical market postings into stable evidence."""

from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import pandas as pd
from src.exceptions.pipeline_exceptions import ETLError

TECH_REQUIRED_COLUMNS = {"job_id", "job_title", "experience_min_yrs", "skills_required", "salary_disclosed", "salary_midpoint_lpa", "work_mode", "scraped_at"}
VALID_WORK_MODES = {"on-site", "hybrid", "remote"}
# Reviewed lexical aliases only. Senior titles are intentionally not collapsed into
# entry-level role families, to avoid distorting their evidence.
REVIEWED_ALIASES = {"ml engineer": "Machine Learning Engineer", "artificial intelligence engineer": "AI Engineer", "ai/ml engineer": "AI Engineer"}


def normalize_market_title(title: str) -> str:
    """Safe lexical normalization; no semantic/fuzzy inference occurs here."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#]+", " ", str(title).casefold())).strip()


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

    def _approved_mappings(self, connection: sqlite3.Connection) -> dict[str, tuple[int, str, float]]:
        rows = connection.execute("SELECT normalized_raw_title, canonical_role_id, mapping_method, confidence FROM market_role_mapping WHERE source_id=? AND dataset_version=? AND review_status='approved'", (self.source.source_id, self.source.dataset_version)).fetchall()
        return {row[0]: (row[1], row[2], row[3]) for row in rows}

    def seed_reviewed_mappings(self, connection: sqlite3.Connection) -> None:
        roles = connection.execute("SELECT role_id, role_name FROM roles").fetchall(); by_name = {name: role_id for role_id, name in roles}
        candidates = {normalize_market_title(name): (name, "exact", 1.0) for name in by_name}
        candidates.update({normalize_market_title(alias): (canonical, "manual_alias", 0.95) for alias, canonical in REVIEWED_ALIASES.items()})
        for normalized, (canonical, method, confidence) in candidates.items():
            if canonical in by_name:
                connection.execute("""INSERT INTO market_role_mapping (source_id, raw_role_title, normalized_raw_title, canonical_role_id, mapping_method, confidence, review_status, dataset_version)
                VALUES (?, ?, ?, ?, ?, ?, 'approved', ?) ON CONFLICT(source_id, normalized_raw_title, dataset_version) DO NOTHING""", (self.source.source_id, normalized, normalized, by_name[canonical], method, confidence, self.source.dataset_version))

    def map_roles(self, data: pd.DataFrame, connection: sqlite3.Connection) -> pd.DataFrame:
        self.seed_reviewed_mappings(connection); mappings = self._approved_mappings(connection)
        names = dict(connection.execute("SELECT role_id, role_name FROM roles").fetchall()); mapped = data.copy()
        mapped["mapping"] = mapped["normalized_raw_title"].map(mappings); mapped["canonical_role_id"] = mapped["mapping"].map(lambda item: item[0] if item else None); mapped["canonical_role_name"] = mapped["canonical_role_id"].map(names)
        unique = mapped["normalized_raw_title"].nunique(); mapped_unique = mapped.loc[mapped["canonical_role_id"].notna(), "normalized_raw_title"].nunique()
        self.last_coverage = MappingCoverage(len(mapped), int(mapped["canonical_role_id"].notna().sum()), int(mapped["canonical_role_id"].isna().sum()), unique, mapped_unique, unique-mapped_unique)
        return mapped

    def aggregate(self, mapped: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for role, group in mapped.dropna(subset=["canonical_role_name"]).groupby("canonical_role_name", sort=True):
            disclosed = group[group["salary_disclosed"].astype(bool) & (group["salary_midpoint_lpa"] > 0)]
            rows.extend([(role, "posting_count", float(len(group))), (role, "fresher_friendly_pct", round(float((group["experience_min_yrs"] <= 1).mean()*100), 2)), (role, "median_experience_years", float(group["experience_min_yrs"].median()))])
            if len(disclosed) >= 5: rows.append((role, "median_salary_lpa", round(float(disclosed["salary_midpoint_lpa"].median()), 2)))
            for mode, count in group["work_mode"].value_counts().items(): rows.append((role, f"work_mode_{mode.casefold().replace(' ', '_')}_pct", round(count/len(group)*100, 2)))
        return pd.DataFrame(rows, columns=["role_name", "metric", "value"])

    def load(self, connection: sqlite3.Connection, observations: pd.DataFrame, sample_size: int) -> None:
        date = self.source.collection_date
        connection.execute("""INSERT INTO market_sources (source_id, source_name, source_url, collection_date, dataset_version, geography, sample_size, license_notes, provenance_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'partial') ON CONFLICT(source_id) DO UPDATE SET source_name=excluded.source_name, source_url=excluded.source_url, collection_date=excluded.collection_date, dataset_version=excluded.dataset_version, geography=excluded.geography, sample_size=excluded.sample_size, license_notes=excluded.license_notes""", (self.source.source_id, self.source.source_name, self.source.source_url, date, self.source.dataset_version, self.source.geography, sample_size, self.source.license_notes))
        connection.execute("DELETE FROM market_observations WHERE source_id=?", (self.source.source_id,))
        connection.executemany("INSERT INTO market_observations (role_name, source_id, metric, value, geography, collected_at, dataset_version, sample_size) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [(row.role_name, self.source.source_id, row.metric, row.value, self.source.geography, date, self.source.dataset_version, sample_size) for row in observations.itertuples(index=False)])
        coverage = self.last_coverage
        connection.execute("INSERT INTO market_ingestion_runs (source_id, dataset_version, accepted_rows, rejected_rows, mapped_rows, unmapped_rows, validation_status) VALUES (?, ?, ?, 0, ?, ?, 'accepted')", (self.source.source_id, self.source.dataset_version, sample_size, coverage.mapped_rows, coverage.unmapped_rows))
        connection.commit()

    def run(self, connection: sqlite3.Connection) -> int:
        data = self.extract_and_validate(); mapped = self.map_roles(data, connection); observations = self.aggregate(mapped); self.load(connection, observations, len(data)); return len(observations)
