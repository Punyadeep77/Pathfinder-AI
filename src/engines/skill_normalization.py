"""Pure, deterministic skill normalization for decision engines."""

from dataclasses import dataclass
import re
from config.constants import PROFICIENCY_VALUES


@dataclass(frozen=True)
class NormalizedSkill:
    canonical_name: str
    category: str = "general"
    parent_skill: str | None = None


class SkillNormalizer:
    """Small controlled vocabulary; aliases never require a graph database."""

    _ALIASES = {
        "python": ("python", "python programming", "python3", "python 3"),
        "machine learning": ("machine learning", "ml", "machine-learning"),
        "power bi": ("power bi", "powerbi", "microsoft power bi"),
        "excel": ("excel", "ms excel", "microsoft excel"),
        "sql": ("sql", "structured query language"),
        "javascript": ("javascript", "java script", "js"),
        "postgresql": ("postgresql", "postgres"),
        "scikit learn": ("scikit learn", "scikit-learn", "sklearn"),
        "c++": ("c++", "cpp", "c plus plus"),
        "node.js": ("node js", "nodejs"),
    }
    _CATEGORIES = {
        "python": ("programming", None), "javascript": ("programming", None),
        "c++": ("programming", None), "sql": ("data", None),
        "power bi": ("analytics", "business intelligence"),
        "machine learning": ("ai", "artificial intelligence"),
    }

    def normalize(self, skill: str) -> NormalizedSkill:
        cleaned = " ".join(re.sub(r"[-.]", " ", str(skill).strip().casefold()).split())
        for canonical, aliases in self._ALIASES.items():
            if cleaned in aliases:
                category, parent = self._CATEGORIES.get(canonical, ("general", None))
                return NormalizedSkill(canonical, category, parent)
        category, parent = self._CATEGORIES.get(cleaned, ("general", None))
        return NormalizedSkill(cleaned, category, parent)

    def same_skill(self, first: str, second: str) -> bool:
        return self.normalize(first).canonical_name == self.normalize(second).canonical_name

    def merge_profile_skills(self, skills: dict[str, str], enabled: bool = True) -> dict[str, str]:
        """Merge aliases deterministically, retaining the highest known proficiency."""
        merged: dict[str, str] = {}
        for name, level in sorted(skills.items(), key=lambda item: (str(item[0]).casefold(), str(item[1]))):
            key = self.normalize(name).canonical_name if enabled else " ".join(str(name).strip().casefold().split())
            current = merged.get(key)
            if current is None or PROFICIENCY_VALUES.get(level, 0.25) > PROFICIENCY_VALUES.get(current, 0.25):
                merged[key] = level
        return merged
