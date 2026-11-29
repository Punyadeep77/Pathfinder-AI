from src.database.connection import (fetch_all,fetch_one)

def get_all_roles():
    return fetch_all("""
        SELECT *
        FROM roles
        ORDER BY role_name
    """)

def get_role(role_id):
    return fetch_one("""
        SELECT *
        FROM roles
        WHERE role_id = ?
    """, (role_id,))

def get_all_skills():
    return fetch_all("""
        SELECT *
        FROM skill_taxonomy
        ORDER BY category, skill_name
    """)

def get_skill(skill_name):
    return fetch_one("""
        SELECT *
        FROM skill_taxonomy
        WHERE skill_name = ?
    """, (skill_name,))


def get_market_observations(role_name):
    return fetch_all("""
        SELECT o.role_name, o.source_id, o.metric, o.value, o.geography, o.collected_at,
               o.dataset_version, o.sample_size, s.provenance_status, s.license_notes,
               s.collection_date
        FROM market_observations o JOIN market_sources s ON s.source_id = o.source_id
        WHERE lower(o.role_name) = lower(?)
        ORDER BY o.source_id, o.metric
    """, (role_name,))


def get_empirical_market_demand(role_name, source_id="indian_tech_jobs_2026"):
    """Return one source's mapped posting evidence and its comparison ceiling.

    Demand is deliberately calculated only from the configured, validated source;
    it is not blended with seed demand scores.
    """
    observations = fetch_all("""
        SELECT metric, value, source_id, collected_at, dataset_version, sample_size
        FROM market_observations
        WHERE lower(role_name) = lower(?) AND source_id = ?
    """, (role_name, source_id))
    posting = next((row for row in observations if row["metric"] == "posting_count"), None)
    if posting is None:
        return None
    maximum = fetch_one("""
        SELECT MAX(value) AS maximum
        FROM market_observations
        WHERE source_id = ? AND metric = 'posting_count'
    """, (source_id,))
    if maximum is None or maximum["maximum"] is None:
        return None
    metrics = {row["metric"]: float(row["value"]) for row in observations}
    return {
        "posting_count": float(posting["value"]),
        "maximum_posting_count": float(maximum["maximum"]),
        "fresher_friendly_pct": metrics.get("fresher_friendly_pct"),
        "source_id": posting["source_id"],
        "collected_at": posting["collected_at"],
        "dataset_version": posting["dataset_version"],
        "sample_size": posting["sample_size"],
    }


def maximum_posting_count():
    row = fetch_one("""
        SELECT MAX(value) AS maximum FROM market_observations
        WHERE metric = 'posting_count'
    """)
    return float(row["maximum"]) if row and row["maximum"] else None


def get_role_skill_stats(role_id):
    table = fetch_one("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'role_skill_stats'
    """)
    if table is None:
        return []
    return fetch_all("""
        SELECT skill_name, importance, posting_count, role_posting_count, pct_of_role,
               source_id, dataset_version, collected_at
        FROM role_skill_stats WHERE role_id = ?
        ORDER BY CASE WHEN source_id = 'seed_role_catalog' THEN 1 ELSE 0 END,
                 pct_of_role DESC, source_id, skill_name
    """, (role_id,))
