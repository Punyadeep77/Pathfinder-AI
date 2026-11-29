APP_NAME = "Pathfinder AI"

VERSION = "1.0"

VERDICTS = [
    "Highly Recommended",
    "Recommended",
    "Reachable With Preparation",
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
    # Intermediate satisfies an entry-level skill requirement.  It should
    # therefore receive full coverage rather than treating every required
    # skill as only half met.
    "Intermediate": 1.00,
    "Advanced": 0.75,
    "Expert": 1.00,
}

# Verdict gates are deliberately separate from final-score weights. Interest
# informs ranking, but does not make an otherwise feasible role ineligible.
RECOMMENDED_CORE_SKILL_MATCH_MINIMUM = 60
HIGHLY_RECOMMENDED_SKILL_MATCH_MINIMUM = 80
INTERNSHIP_LEVEL_EXPERIENCE_GAP_MAXIMUM_YEARS = 1
INTERNSHIP_LEVEL_USER_TYPES = frozenset({"student", "fresher"})

ROLE_SKILL_WEIGHTS = {"Core": 1.0, "Important": 0.65, "Optional": 0.25}

ROLE_SKILL_IMPORTANCE_THRESHOLDS = {"core": 0.40, "important": 0.15}
ROLE_SKILL_FAMILY_MAP = {
    "Data Analyst": "Data Analyst / BI", "Business Intelligence Analyst": "Data Analyst / BI",
    "Product Analyst": "Data Analyst / BI", "Business Analyst": "Business Analyst",
    "Analytics Engineer": "Data Engineer", "Data Engineer": "Data Engineer",
    "Data Architect": "Data Engineer", "Data Scientist": "Data Scientist / ML",
    "Machine Learning Engineer": "Data Scientist / ML", "AI Engineer": "Data Scientist / ML",
    "Backend Developer": "Backend", "Software Engineer": "Software Engineer",
    "Frontend Developer": "Frontend", "Full Stack Developer": "Full Stack",
    "QA Engineer": "QA / Test", "Cloud Engineer": "DevOps / Cloud / SRE",
    "DevOps Engineer": "DevOps / Cloud / SRE", "MLOps Engineer": "DevOps / Cloud / SRE",
    "Site Reliability Engineer": "DevOps / Cloud / SRE", "Cybersecurity Analyst": "Security",
    "Database Administrator": "Data Engineer", "Network Engineer": "DevOps / Cloud / SRE",
    "Product Manager": "Product Manager", "Technical Program Manager": "Project / Program Mgr",
}

DECISION_CONFIGURATIONS = {
    "skill_only": {"skill": True, "market": False, "timeline": False, "experience": False,
                   "normalization": False, "proficiency": False, "constraints": False, "interest": False},
    "market_only": {"skill": False, "market": True, "timeline": False, "experience": False,
                    "normalization": False, "proficiency": False, "constraints": False, "interest": False},
    "skill_market": {"skill": True, "market": True, "timeline": False, "experience": False,
                     "normalization": True, "proficiency": False, "constraints": False, "interest": False},
    "skill_market_feasibility": {"skill": True, "market": True, "timeline": True, "experience": True,
                                  "normalization": True, "proficiency": True, "constraints": False, "interest": False},
    "full_pathfinder": {"skill": True, "market": True, "timeline": True, "experience": True,
                        "normalization": True, "proficiency": True, "constraints": True, "interest": True},
}

EVIDENCE_COMPLETENESS_WEIGHTS = {
    "skill": 0.20, "timeline": 0.15, "experience": 0.15, "market": 0.20,
    "salary": 0.10, "provenance": 0.10, "mapping": 0.05, "sample": 0.05,
}

CONFIDENCE_THRESHOLDS = {"high": 85.0, "medium": 60.0}

SCORING_WEIGHTS = {
    "skill": 0.35, "interest": 0.15, "market": 0.20, "timeline": 0.15, "experience": 0.10,
}

# The validated Kaggle posting source is the authoritative market-demand
# source when it contains a reviewed mapping for a role.  Log scaling keeps a
# large scraped-title skew from turning every lower-volume mapped role into a
# zero while retaining the source's ordering.
EMPIRICAL_MARKET_SOURCE_ID = "indian_tech_jobs_2026"
EMPIRICAL_DEMAND_FLOOR = 30.0

# Controlled families provide deterministic related-interest evidence without
# treating arbitrary string overlap as a career relationship.
CAREER_INTEREST_FAMILIES = {
    "analytics": frozenset({
        "Data Analyst", "Business Analyst", "Business Intelligence Analyst", "Product Analyst", "Analytics Engineer",
        "Data Analytics", "Business Analytics", "Business Intelligence", "Product Analytics", "Analytics Engineering",
    }),
    "data_ml": frozenset({
        "Data Engineer", "Data Scientist", "Machine Learning Engineer", "AI Engineer", "MLOps Engineer", "Data Architect",
        "Data Engineering", "Data Science", "Machine Learning", "Artificial Intelligence", "MLOps",
    }),
    "software": frozenset({
        "Software Engineer", "Backend Developer", "Frontend Developer", "Full Stack Developer", "QA Engineer",
        "Software Development", "Backend Development", "Frontend Development", "Quality Assurance",
    }),
    "infrastructure": frozenset({
        "Cloud Engineer", "DevOps Engineer", "Cybersecurity Analyst", "Database Administrator", "Network Engineer", "Site Reliability Engineer",
        "Cloud Computing", "DevOps", "Cybersecurity", "Database Administration", "Networking", "Infrastructure",
    }),
    "mechanical_manufacturing": frozenset({
        "Mechanical Design Engineer", "Production Engineer", "Quality Engineer", "Maintenance Engineer", "Graduate Engineer Trainee (Mechanical)",
        "Mechanical Engineering", "Manufacturing Engineering", "Quality Engineering", "Maintenance Engineering",
    }),
}

# Reviewed behavioural phrases.  These are deliberately narrower than free-text
# semantic matching: each phrase names a concrete type of work and maps to an
# existing canonical domain.
CAREER_INTEREST_PHRASES = {
    "Data Analytics": frozenset({
        "working with data", "data analysis", "data analytics", "data visualization",
        "data visualisation", "building dashboards", "working on dashboards", "dashboards",
    }),
    "Cloud Computing": frozenset({"cloud infrastructure", "cloud platforms", "aws cloud", "azure cloud"}),
    "Cybersecurity": frozenset({"cyber security", "information security", "security operations"}),
    "Software Development": frozenset({"software development", "building applications", "web development"}),
}

# ==========================
# SCORE LIMITS
# ==========================

MIN_SCORE = 0
MAX_SCORE = 100
