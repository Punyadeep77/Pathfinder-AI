APP_NAME = "Pathfinder AI"

VERSION = "1.0"

VERDICTS = [
    "Highly Recommended",
    "Recommended",
    "Neutral",
    "High Risk",
    "Not Recommended Currently"
]

# ==========================
# DATASET SCHEMA
# ==========================

REQUIRED_ROLE_COLUMNS = [
    "role_id",
    "role_name",
    "industry",
    "domain",
    "role_description",
    "entry_level",
    "minimum_experience_years",
    "average_salary_lpa",
    "market_demand_score",
    "competition_score",
    "growth_score",
    "automation_risk_score",
    "preparation_months",
    "coding_intensity",
    "mathematics_intensity",
    "communication_intensity",
    "work_life_balance",
    "work_mode",
    "travel_required",
    "client_interaction",
    "leadership_required",
    "networking_required",
    "shift_type",
    "remote_opportunity",
    "required_skills",
    "preferred_skills",
    "recommended_certifications",
    "portfolio_required",
    "future_growth_roles",
    "role_characteristics"
]

NUMERIC_COLUMNS = [
    "role_id",
    "minimum_experience_years",
    "average_salary_lpa",
    "market_demand_score",
    "competition_score",
    "growth_score",
    "automation_risk_score",
    "preparation_months",
    "coding_intensity",
    "mathematics_intensity",
    "communication_intensity",
    "work_life_balance"
]

LIST_COLUMNS = [
    "required_skills",
    "preferred_skills",
    "recommended_certifications",
    "future_growth_roles",
    "role_characteristics"
]

TEXT_COLUMNS = [
    "role_name",
    "industry",
    "domain",
    "role_description",
    "entry_level",
    "work_mode",
    "travel_required",
    "client_interaction",
    "leadership_required",
    "networking_required",
    "shift_type",
    "remote_opportunity",
    "portfolio_required"
]

# ==========================
# VALID VALUES
# ==========================

YES_NO_VALUES = {
    "Yes",
    "No"
}

SKILL_LEVELS = {
    "Beginner",
    "Intermediate",
    "Advanced",
    "Expert"
}

# Deterministic decision configuration.  These values are deliberately kept in
# one place so research baselines and ablations do not change engine code.
PROFICIENCY_VALUES = {
    "Unknown": 0.25,
    "Beginner": 0.25,
    "Intermediate": 0.50,
    "Advanced": 0.75,
    "Expert": 1.00,
}

ROLE_SKILL_WEIGHTS = {"Core": 1.0, "Important": 0.65, "Optional": 0.25}

DECISION_CONFIGURATIONS = {
    "skill_only": {"skill": True, "market": False, "timeline": False, "experience": False,
                   "normalization": False, "proficiency": False, "constraints": False,
                   "interest": False, "context": False},
    "market_only": {"skill": False, "market": True, "timeline": False, "experience": False,
                    "normalization": False, "proficiency": False, "constraints": False,
                    "interest": False, "context": False},
    "skill_market": {"skill": True, "market": True, "timeline": False, "experience": False,
                     "normalization": True, "proficiency": False, "constraints": False,
                     "interest": False, "context": False},
    "skill_market_feasibility": {"skill": True, "market": True, "timeline": True, "experience": True,
                                  "normalization": True, "proficiency": True, "constraints": False,
                                  "interest": False, "context": False},
    "full_pathfinder": {"skill": True, "market": True, "timeline": True, "experience": True,
                        "normalization": True, "proficiency": True, "constraints": True,
                        "interest": True, "context": True},
}

EVIDENCE_COMPLETENESS_WEIGHTS = {
    "skill": 0.20, "timeline": 0.15, "experience": 0.15, "market": 0.20,
    "salary": 0.10, "provenance": 0.10, "mapping": 0.05, "sample": 0.05,
}

CONFIDENCE_THRESHOLDS = {"high": 85.0, "medium": 60.0}

SCORING_WEIGHTS = {
    "skill": 0.35, "interest": 0.15, "market": 0.20,
    "timeline": 0.15, "experience": 0.10, "context": 0.05,
}

# ==========================
# SCORE LIMITS
# ==========================

MIN_SCORE = 0
MAX_SCORE = 100
