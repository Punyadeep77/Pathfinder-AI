"""Reproducible evaluation of the reviewable synthetic persona benchmark."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean

from config.constants import DECISION_CONFIGURATIONS, SKILL_LEVELS
from config.settings import BASE_DIR
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.research.metrics import (
    constraint_violation_rate,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)
from src.services.recommendation_service import RecommendationService


BENCHMARK_PATH = BASE_DIR / "data" / "benchmarks" / "synthetic_persona_benchmark_v1.csv"
VALID_USER_TYPES = frozenset({"student", "fresher", "career_switcher", "professional"})
REQUIRED_COLUMNS = frozenset({
    "persona_id", "user_type", "education", "branch", "current_year", "cgpa",
    "experience_years", "timeline_months", "learning_hours_week", "skills",
    "positive_preferences", "negative_preferences", "career_interests",
    "acceptable_roles", "label_status", "label_notes", "data_origin",
})


@dataclass(frozen=True)
class LabelledPersona:
    persona_id: str
    identity: CareerIdentity
    acceptable_roles: frozenset[str]
    label_status: str
    label_notes: str


def _parts(value: str) -> list[str]:
    return [item.strip() for item in (value or "").split("|") if item.strip()]


def _skills(value: str) -> dict[str, str]:
    skills: dict[str, str] = {}
    for item in _parts(value):
        name, separator, level = item.partition("=")
        if not separator or not name.strip() or level.strip() not in SKILL_LEVELS:
            raise ValueError(
                "skills must use canonical 'skill=level' pipe-delimited values; "
                f"received {item!r}"
            )
        skills[name.strip()] = level.strip()
    return skills


def load_labelled_personas(path: Path = BENCHMARK_PATH) -> list[LabelledPersona]:
    """Load a reviewable benchmark; reject incomplete labels rather than guessing."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = frozenset(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"Benchmark is missing columns: {', '.join(sorted(missing))}")
        rows = list(reader)

    if not 40 <= len(rows) <= 60:
        raise ValueError("Benchmark must contain 40 to 60 labelled personas")

    personas: list[LabelledPersona] = []
    identifiers: set[str] = set()
    for row in rows:
        persona_id = (row["persona_id"] or "").strip()
        user_type = (row["user_type"] or "").strip()
        acceptable_roles = frozenset(_parts(row["acceptable_roles"]))
        if not persona_id or persona_id in identifiers:
            raise ValueError(f"Benchmark persona_id must be unique and non-empty: {persona_id!r}")
        if user_type not in VALID_USER_TYPES:
            raise ValueError(f"{persona_id} has unsupported user_type {user_type!r}")
        if not acceptable_roles:
            raise ValueError(f"{persona_id} must have at least one expert-labelled acceptable role")
        if not (row["label_status"] or "").strip():
            raise ValueError(f"{persona_id} must record a label_status for review")
        if (row["data_origin"] or "").strip() != "synthetic_realistic":
            raise ValueError(f"{persona_id} must be labelled synthetic_realistic")
        identifiers.add(persona_id)
        try:
            identity = CareerIdentity(
                name=persona_id,
                education=row["education"].strip(),
                branch=row["branch"].strip(),
                current_year=row["current_year"].strip(),
                cgpa=float(row["cgpa"]),
                experience_years=float(row["experience_years"]),
                timeline_months=int(row["timeline_months"]),
                learning_hours_week=int(row["learning_hours_week"]),
                skills=_skills(row["skills"]),
                positive_preferences=_parts(row["positive_preferences"]),
                negative_preferences=_parts(row["negative_preferences"]),
                career_interests=_parts(row["career_interests"]),
                user_type=user_type,
            )
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid benchmark persona {persona_id}: {error}") from error
        personas.append(LabelledPersona(
            persona_id=persona_id,
            identity=identity,
            acceptable_roles=acceptable_roles,
            label_status=row["label_status"].strip(),
            label_notes=row["label_notes"].strip(),
        ))
    return personas


def evaluate_configuration(
    personas: list[LabelledPersona], roles: list[CareerRole], configuration: str, k: int = 5,
) -> dict[str, float | int | str]:
    """Evaluate one configured ranker without salary-model enrichment.

    Salary prediction is presentation enrichment, not a decision component, so it is
    deliberately excluded from a ranking benchmark.
    """
    if configuration not in DECISION_CONFIGURATIONS:
        raise ValueError(f"Unknown decision configuration: {configuration}")
    if not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")
    role_by_name = {role.role_name: role for role in roles}
    unknown_labels = sorted({name for persona in personas for name in persona.acceptable_roles} - set(role_by_name))
    if unknown_labels:
        raise ValueError(f"Benchmark labels roles not in the active dataset: {', '.join(unknown_labels)}")

    service = RecommendationService(configuration)
    precision_values: list[float] = []
    recall_values: list[float] = []
    ndcg_values: list[float] = []
    violation_values: list[float] = []
    mrr_evaluations: list[tuple[list[str], set[str]]] = []
    for persona in personas:
        verdicts = service.evaluate_all_roles(persona.identity, roles, include_ml_predictions=False)
        ranked = sorted(
            (verdict for verdict in verdicts if verdict.hard_constraint_status != "excluded"),
            key=lambda verdict: (-verdict.final_score, verdict.role_name),
        )[:k]
        recommended = [verdict.role_name for verdict in ranked]
        relevant = set(persona.acceptable_roles)
        precision_values.append(precision_at_k(recommended, relevant, k))
        recall = recall_at_k(recommended, relevant, k)
        ndcg = ndcg_at_k(recommended, relevant, k)
        if recall is not None:
            recall_values.append(recall)
        if ndcg is not None:
            ndcg_values.append(ndcg)
        mrr_evaluations.append((recommended, relevant))
        violation_values.append(constraint_violation_rate(
            [role_by_name[name] for name in recommended], persona.identity.negative_preferences
        ) or 0.0)

    return {
        "configuration": configuration,
        "k": k,
        "persona_count": len(personas),
        "precision_at_k": fmean(precision_values) if precision_values else 0.0,
        "recall_at_k": fmean(recall_values) if recall_values else 0.0,
        "ndcg_at_k": fmean(ndcg_values) if ndcg_values else 0.0,
        "mrr": mean_reciprocal_rank(mrr_evaluations),
        "constraint_violation_rate": fmean(violation_values) if violation_values else 0.0,
    }


def evaluate_all_configurations(
    path: Path = BENCHMARK_PATH, k: int = 5,
) -> list[dict[str, float | int | str]]:
    personas = load_labelled_personas(path)
    roles = RecommendationService().load_roles()
    return [evaluate_configuration(personas, roles, configuration, k) for configuration in DECISION_CONFIGURATIONS]
