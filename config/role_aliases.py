"""Reviewed lexical mappings from source titles to canonical role names."""

# Shared by market ingestion and salary-model feature preparation.  Keys are
# normalized with lowercase whitespace before lookup; mappings are reviewed,
# lexical equivalences rather than fuzzy inference.
ROLE_ALIASES = {
    "ai/ml engineer": "Machine Learning Engineer",
    "ai ml engineer": "Machine Learning Engineer",
    "ml engineer": "Machine Learning Engineer",
    "machine learning engineer": "Machine Learning Engineer",
    "artificial intelligence engineer": "AI Engineer",
    "python developer": "Backend Developer",
    "software developer": "Software Engineer",
    "application developer": "Software Engineer",
    "java developer": "Backend Developer",
    "dot net developer": "Backend Developer",
    "full stack developer": "Full Stack Developer",
    "fullstack developer": "Full Stack Developer",
    "web developer": "Full Stack Developer",
    "software engineer": "Software Engineer",
    "data scientist": "Data Scientist",
    "data analyst": "Data Analyst",
    "data engineer": "Data Engineer",
    "business analyst": "Business Analyst",
    "cloud engineer": "Cloud Engineer",
    "cybersecurity analyst": "Cybersecurity Analyst",
}

# Approved contextual mappings for postings whose titles are too generic. A
# rule requires all three source fields: category, compatible skill domain, and
# at least one listed skill phrase. These are lexical checks, never fuzzy.
CONTEXTUAL_ROLE_RULES = {
    "Data Analyst": {
        "canonical": "Data Analyst",
        "domains": frozenset({"Business Intelligence", "AI/ML/DL"}),
        "skills": frozenset({"sql", "excel", "power bi", "tableau", "data analysis", "data analytics", "data visualization", "reporting", "dashboard", "analytics"}),
    },
    "Business Analyst": {
        "canonical": "Business Analyst",
        "domains": frozenset({"Business Intelligence"}),
        "skills": frozenset({"business analysis", "requirements", "stakeholder", "process", "business process", "sql", "power bi", "analytics"}),
    },
    "Data Engineer": {
        "canonical": "Data Engineer",
        "domains": frozenset({"Data Engineering", "Cloud & DevOps", "Business Intelligence"}),
        "skills": frozenset({"data engineering", "etl", "data pipelines", "data warehouse", "spark", "airflow", "hadoop", "kafka", "snowflake", "databricks"}),
    },
    "Data Scientist": {
        "canonical": "Data Scientist",
        "domains": frozenset({"Data Science", "AI/ML/DL"}),
        "skills": frozenset({"machine learning", "data science", "statistics", "python", "predictive", "deep learning", "natural language processing", "modeling"}),
    },
    "Machine Learning Engineer": {
        "canonical": "Machine Learning Engineer",
        "domains": frozenset({"AI/ML/DL"}),
        "skills": frozenset({"machine learning", "deep learning", "tensorflow", "pytorch", "model deployment", "mlops", "natural language processing"}),
    },
    "Python Developer": {
        "canonical": "Backend Developer",
        "domains": frozenset({"Data Science", "Cloud & DevOps"}),
        "skills": frozenset({"django", "flask", "fastapi", "api", "backend", "rest"}),
    },
}
