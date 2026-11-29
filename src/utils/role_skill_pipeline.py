"""Curate provenance-bearing role skills from supplied market files."""

from pathlib import Path
import sqlite3

import pandas as pd

from config.constants import ROLE_SKILL_FAMILY_MAP, ROLE_SKILL_IMPORTANCE_THRESHOLDS
from src.engines.skill_normalization import SkillNormalizer
from src.exceptions.pipeline_exceptions import ETLError
from src.utils.market_pipeline import MarketSource, TechMarketPipeline


class RoleSkillPipeline:
    """Derive curated skills; the seed catalog remains an explicit fallback."""

    AGGREGATE_SOURCE_ID = "skills_2026_by_role"
    POSTING_SOURCE_ID = "indian_tech_jobs_2026"
    DATASET_VERSION = "local-file-unknown-version"

    def __init__(self, aggregate_file: Path, postings_file: Path):
        self.aggregate_file = Path(aggregate_file)
        self.postings_file = Path(postings_file)
        self.normalizer = SkillNormalizer()

    @staticmethod
    def _importance(pct: float) -> str:
        if pct / 100 >= ROLE_SKILL_IMPORTANCE_THRESHOLDS["core"]:
            return "Core"
        if pct / 100 >= ROLE_SKILL_IMPORTANCE_THRESHOLDS["important"]:
            return "Important"
        return "Optional"

    def _aggregate_rows(self, connection: sqlite3.Connection) -> list[tuple]:
        data = pd.read_csv(self.aggregate_file)
        required = {"role_family", "role_postings", "skill", "postings_with_skill", "pct_of_role"}
        if required - set(data.columns):
            raise ETLError("Aggregate role-skill dataset is missing required columns.")
        roles = dict(connection.execute("SELECT role_name, role_id FROM roles").fetchall())
        rows = []
        for role_name, family in ROLE_SKILL_FAMILY_MAP.items():
            role_id = roles.get(role_name)
            if role_id is None:
                continue
            for item in data[data["role_family"] == family].itertuples(index=False):
                pct = float(item.pct_of_role)
                rows.append((
                    role_id, self.normalizer.normalize(item.skill).canonical_name,
                    self._importance(pct), int(item.postings_with_skill), int(item.role_postings), pct,
                    self.AGGREGATE_SOURCE_ID, self.DATASET_VERSION, "unknown",
                ))
        return rows

    def _posting_rows(self, connection: sqlite3.Connection, data: pd.DataFrame | None = None) -> list[tuple]:
        market = TechMarketPipeline(
            self.postings_file,
            MarketSource(self.POSTING_SOURCE_ID, "Indian Tech Job Market 2026 (local supplied file)",
                         "", self.DATASET_VERSION, "India"),
        )
        data = data if data is not None else market.extract_and_validate()
        mapped = market.map_roles(data, connection).dropna(subset=["canonical_role_id"])
        dates = sorted(data["scraped_at"].unique())
        collected_at = dates[0] if len(dates) == 1 else f"{dates[0]} to {dates[-1]}"
        rows = []
        for role_id, group in mapped.groupby("canonical_role_id"):
            counts = {}
            for value in group["skills_required"]:
                for skill in str(value).split(","):
                    text = skill.strip()
                    if text and text.casefold() not in {"not available", "na", "n/a"}:
                        canonical = self.normalizer.normalize(text).canonical_name
                        counts[canonical] = counts.get(canonical, 0) + 1
            for skill, count in counts.items():
                pct = round(count / len(group) * 100, 2)
                rows.append((
                    int(role_id), skill, self._importance(pct), count, len(group), pct,
                    self.POSTING_SOURCE_ID, self.DATASET_VERSION, collected_at,
                ))
        return rows

    def run(self, connection: sqlite3.Connection, postings_data: pd.DataFrame | None = None) -> int:
        if not self.aggregate_file.exists() or not self.postings_file.exists():
            raise ETLError("Role-skill source file does not exist.")
        rows = self._aggregate_rows(connection) + self._posting_rows(connection, postings_data)
        connection.execute("DELETE FROM role_skill_stats")
        connection.executemany("""
            INSERT INTO role_skill_stats (
                role_id, skill_name, importance, posting_count, role_posting_count,
                pct_of_role, source_id, dataset_version, collected_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)
        connection.commit()
        return len(rows)
