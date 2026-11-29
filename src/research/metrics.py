"""Deterministic research metrics for externally ranked recommendations.

``k`` must be positive. Rankings must arrive deterministically sorted; the evaluation
runner breaks score ties by canonical role name before calling these functions. Duplicate
role names retain only their first rank for relevance. Precision@K is hits/K, including
when fewer than K items exist. Recall@K, F1@K and NDCG@K are ``None`` when relevance is
undefined (an empty relevant set). MRR averages one ranking/relevant-set pair per profile.
Constraint violation rate uses role_violates on recommended roles and is zero when
there are no recommendations. Benchmark aggregation excludes undefined relevance
metrics rather than converting them to zero.
"""

import math
from src.engines.constraint_filter import role_violates


def _validate_k(k: int) -> None:
    if not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")


def _unique_relevance(recommended: list[str], relevant: set[str], k: int) -> list[bool]:
    _validate_k(k)
    seen: set[str] = set()
    hits = []
    for item in recommended[:k]:
        hits.append(item in relevant and item not in seen)
        seen.add(item)
    return hits


def precision_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    return sum(_unique_relevance(recommended, relevant, k)) / k


def recall_at_k(recommended: list[str], relevant: set[str], k: int) -> float | None:
    if not relevant:
        _validate_k(k)
        return None
    return sum(_unique_relevance(recommended, relevant, k)) / len(relevant)


def f1_at_k(recommended: list[str], relevant: set[str], k: int) -> float | None:
    precision, recall = precision_at_k(recommended, relevant, k), recall_at_k(recommended, relevant, k)
    if recall is None:
        return None
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def ndcg_at_k(recommended: list[str], relevant: set[str], k: int) -> float | None:
    if not relevant:
        _validate_k(k)
        return None
    dcg = sum(1 / math.log2(index + 2) for index, hit in enumerate(_unique_relevance(recommended, relevant, k)) if hit)
    ideal = sum(1 / math.log2(index + 2) for index in range(min(k, len(relevant))))
    return dcg / ideal


def mean_reciprocal_rank(evaluations: list[tuple[list[str], set[str]]]) -> float:
    if not evaluations:
        return 0.0
    values = []
    for ranking, relevant in evaluations:
        if not relevant:
            continue
        rank = next((index + 1 for index, item in enumerate(ranking) if item in relevant), None)
        values.append(1 / rank if rank else 0.0)
    return sum(values) / len(values) if values else 0.0


def constraint_violation_rate(recommended_roles: list, preferences: list[str]) -> float:
    if not recommended_roles:
        return 0.0
    roles = [item[0] if isinstance(item, tuple) else item for item in recommended_roles]
    return sum(bool(role_violates(role, preferences)) for role in roles) / len(roles)
