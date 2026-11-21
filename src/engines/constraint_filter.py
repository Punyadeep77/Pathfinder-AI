"""Hard-constraint stage. It runs before ranking and records exclusions."""

from dataclasses import dataclass
import re

from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole


@dataclass(frozen=True)
class ConstraintExclusion:
    role_name: str
    constraint: str
    reason: str


class HardConstraintFilter:
    _HIGH_OR_MEDIUM = {"medium", "high", "yes"}

    def exclusions(self, user: CareerIdentity, role: CareerRole) -> list[ConstraintExclusion]:
        return [ConstraintExclusion(role.role_name, field, reason)
                for field, reason in role_violates(role, user.negative_preferences)]


def role_violates(role: CareerRole, preferences: list[str]) -> list[tuple[str, str]]:
    """Return hard-constraint field/reason pairs without mutating or ranking roles."""
    high_or_medium = {"medium", "high", "yes"}
    values = {
        "no_networking": ("networking_required", role.networking_required, "Role requires networking-related work"),
        "no_client_facing": ("client_interaction", role.client_interaction, "Role requires client-facing work"),
        "no_travel": ("travel_required", role.travel_required, "Role requires travel"),
        "no_night_shifts": ("shift_type", role.shift_type, "Role may require non-day shifts"),
    }
    result: list[tuple[str, str]] = []
    for preference in preferences:
        if preference == "no_heavy_coding" and role.coding_intensity >= 4:
            result.append(("coding_intensity", "Role requires heavy coding"))
        elif preference == "no_sales":
            sales_indicators = " ".join([role.role_name, role.domain, role.role_description, *role.role_characteristics]).casefold()
            if re.search(r"\bsales\b|\bbusiness\s+development\b", sales_indicators):
                result.append(("sales_required", "Role requires sales-related work, which conflicts with your hard preference."))
        elif preference in values:
            field, value, reason = values[preference]
            conflicts = value.lower() != "day" if preference == "no_night_shifts" else value.lower() in high_or_medium
            if conflicts:
                result.append((field, f"{reason}, which conflicts with your hard preference."))
    return result
