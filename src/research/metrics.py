"""Research metrics.

Duplicate recommendations retain their rank but may contribute relevance only once.
Empty rankings/relevance return 0.0; ``k`` must be positive. MRR accepts one
ranking and relevant-set pair per evaluated profile.
"""

import math


def _validate_k(k: int) -> None:
    if not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")


def _unique_relevance(recommended: list[str], relevant: set[str], k: int) -> list[bool]:
    _validate_k(k)
    seen = set()
    values = []
    for item in recommended[:k]:
        values.append(item in relevant and item not in seen)
        seen.add(item)
    return values


def precision_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    items = recommended[:k]
    return sum(_unique_relevance(recommended, relevant, k)) / len(items) if items else 0.0


def recall_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    return sum(_unique_relevance(recommended, relevant, k)) / len(relevant) if relevant else 0.0


def f1_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    precision = precision_at_k(recommended, relevant, k)
    recall = recall_at_k(recommended, relevant, k)
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def ndcg_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    dcg = sum((1 / math.log2(index + 2)) for index, hit in enumerate(_unique_relevance(recommended, relevant, k)) if hit)
    ideal = sum(1 / math.log2(index + 2) for index in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0


def mean_reciprocal_rank(evaluations: list[tuple[list[str], set[str]]]) -> float:
    if not evaluations:
        return 0.0
    reciprocal_ranks = []
    for ranking, relevant in evaluations:
        rank = next((index + 1 for index, item in enumerate(ranking) if item in relevant), None)
        reciprocal_ranks.append(1 / rank if rank else 0.0)
    return sum(reciprocal_ranks) / len(reciprocal_ranks)


def constraint_violation_rate(recommendations: list) -> float:
    """Fraction of recommended roles that violate a hard constraint."""
    if not recommendations:
        return 0.0
    return sum(getattr(item, "hard_constraint_status", "clear") == "excluded" for item in recommendations) / len(recommendations)
