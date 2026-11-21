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


def maximum_posting_count():
    row = fetch_one("""
        SELECT MAX(value) AS maximum FROM market_observations
        WHERE metric = 'posting_count'
    """)
    return float(row["maximum"]) if row and row["maximum"] else None
