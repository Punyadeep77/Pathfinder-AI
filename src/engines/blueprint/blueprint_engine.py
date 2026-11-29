"""Deterministic Career Blueprint Engine.

Generates a tailored, phased milestone roadmap, portfolio deliverables,
and interview preparation strategy based on evaluated skill gaps,
available weekly study hours, and placement timeline constraints.
Pure engine: no I/O, no network, no LLM dependencies.
"""

from typing import List
from src.models.career_blueprint import BlueprintMilestone, CareerBlueprint
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.models.career_verdict import CareerVerdict


# Domain-specific milestone project recommendations
ROLE_PROJECT_BLUEPRINTS = {
    "Data Scientist": [
        "End-to-End Predictive ML Service: Train an ensemble model, build a FastAPI inference endpoint, and deploy with Docker.",
        "Customer Lifetime Value (LTV) & Churn Prediction: Feature store engineering, model explainability with SHAP, and automated retraining pipeline.",
    ],
    "Machine Learning Engineer": [
        "Production MLOps Pipeline: Automated training, experiment tracking with MLflow, containerized deployment, and drift monitoring.",
        "Real-Time Feature Pipeline & Low-Latency API: Model quantization, ONNX runtime optimization, and sub-50ms inference server.",
    ],
    "Data Analyst": [
        "Executive Revenue & Cohort Analysis Dashboard: Star-schema data modeling in SQL with interactive drill-down views in Power BI/Tableau.",
        "E-Commerce Exploratory & Funnel Analysis: Clean raw transaction datasets, conduct statistical hypothesis tests, and derive business retention strategies.",
    ],
    "Business Analyst": [
        "Market Expansion Business Case: Financial sensitivity modeling in Excel, stakeholder KPI dashboard, and process flow documentation.",
        "Product Feature Adoption & Funnel Analysis: User event logging analysis, churn root-cause report, and executive recommendation deck.",
    ],
    "Data Engineer": [
        "Scalable Data Lakehouse Pipeline: Ingest streaming and batch sources, partition with Parquet, and build medallion architecture transformations.",
        "Automated ETL Orchestration with Airflow: Data quality validation with Great Expectations, PostgreSQL sink, and error alerting.",
    ],
    "Software Engineer": [
        "Distributed High-Concurrency Microservice: REST API with PostgreSQL, Redis cache, JWT authentication, and unit test suite.",
        "Event-Driven Order Processing System: Async queue integration, transactional outbox pattern, and Docker Compose orchestration.",
    ],
    "Backend Developer": [
        "Secure Multi-Tenant RESTful API: Role-based access control, database migrations, rate limiting, and automated CI/CD pipeline.",
        "High-Throughput Caching & Query Optimization: Redis read-through caching, database connection pooling, and benchmark load testing.",
    ],
    "Frontend Developer": [
        "Responsive Production Web App: Component library architecture, client-side state management, accessibility compliance, and Lighthouse 95+ score.",
        "Interactive Analytics Dashboard: Dynamic data visualization charts, dark/light theme toggle, and optimistic UI updates.",
    ],
    "Full Stack Developer": [
        "Full-Stack SaaS Application: Next.js/React frontend, FastAPI/Node backend, Stripe billing integration, and PostgreSQL database.",
        "Collaborative Real-Time Workspace: WebSockets synchronization, optimistic locking, and responsive layout.",
    ],
    "Cloud Engineer": [
        "Multi-Tier Highly Available Infrastructure: Deploy auto-scaling web application on AWS/Azure using Infrastructure as Code (Terraform).",
        "Zero-Downtime CI/CD & Monitoring Setup: GitHub Actions pipeline, container registry deployment, Prometheus & Grafana alerting.",
    ],
    "DevOps Engineer": [
        "GitOps Kubernetes Deployment Pipeline: ArgoCD sync, Helm chart packaging, ingress controller, and automated rollback triggers.",
        "Infrastructure Hardening & Observability: Centralized ELK/Loki logging, secret management with Vault, and automated vulnerability scanning.",
    ],
    "Cybersecurity Analyst": [
        "Enterprise Threat Detection & SIEM Lab: Configure Splunk/Wazuh, analyze simulated brute-force and SQLi attacks, and write incident report.",
        "Web Application Vulnerability Assessment: Conduct OWASP Top 10 security audit against vulnerable demo app and develop remediation plan.",
    ],
    "Mechanical Design Engineer": [
        "Parametric Mechanical Assembly in SolidWorks: Detailed 3D CAD modeling, GD&T tolerance analysis, and manufacturing drafting.",
        "Structural Finite Element Analysis (FEA): Static stress and deformation simulation of a load-bearing bracket with material optimization.",
    ],
}

DEFAULT_PROJECTS = [
    "Production-Grade Applied Capstone: End-to-end implementation solving a real business problem with version control, tests, and documentation.",
    "Portfolio Case Study: Interactive web demo or detailed GitHub repository with architecture diagram and live demonstration.",
]


class BlueprintEngine:
    """Pure engine that transforms evaluated verdict and user profile into a personalized blueprint."""

    def generate_blueprint(
        self,
        user: CareerIdentity,
        role: CareerRole,
        verdict: CareerVerdict,
    ) -> CareerBlueprint:
        timeline_months = max(1, int(user.timeline_months))
        weekly_hours = max(5, int(user.learning_hours_week))
        total_weeks = timeline_months * 4
        total_study_hours = total_weeks * weekly_hours

        # Calculate estimated preparation effort based on missing skills and role difficulty
        core_missing = list(verdict.core_missing_skills) or [s for s in role.required_skills if s in verdict.missing_skills]
        optional_missing = list(verdict.optional_missing_skills) or [s for s in role.preferred_skills if s in verdict.missing_skills]

        # Skill learning estimate: ~25 hours per core skill, ~15 hours per optional skill
        base_prep_hours = len(core_missing) * 25 + len(optional_missing) * 15 + (role.coding_intensity * 10) + 40
        estimated_required_hours = max(60, base_prep_hours)

        # Calibrate feasibility status
        if total_study_hours >= estimated_required_hours * 1.25:
            feasibility_status = "Comfortable Pace"
        elif total_study_hours >= estimated_required_hours * 0.9:
            feasibility_status = "Feasible & Balanced"
        elif total_study_hours >= estimated_required_hours * 0.65:
            feasibility_status = "Intensive Schedule Required"
        else:
            feasibility_status = "Timeline Constrained (High Study Pace Needed)"
        if verdict.verdict == "Reachable With Preparation":
            feasibility_status = f"Reachable With Preparation · {feasibility_status}"

        milestones = self._build_milestones(
            total_weeks=total_weeks,
            weekly_hours=weekly_hours,
            core_missing=core_missing,
            optional_missing=optional_missing,
            role=role,
            verdict=verdict,
        )

        portfolio_strategy = self._build_portfolio_strategy(role, verdict)
        certifications = list(role.recommended_certifications) if role.recommended_certifications else [
            f"Industry Standard Practitioner in {role.domain}",
        ]
        interview_strategy = self._build_interview_strategy(role, user)
        resume_items = self._build_resume_action_items(role, core_missing, verdict)

        return CareerBlueprint(
            role_name=role.role_name,
            target_timeline_months=timeline_months,
            weekly_hours_available=weekly_hours,
            total_study_hours=total_study_hours,
            estimated_required_hours=estimated_required_hours,
            feasibility_status=feasibility_status,
            milestones=milestones,
            portfolio_strategy=portfolio_strategy,
            recommended_certifications=certifications,
            interview_prep_strategy=interview_strategy,
            resume_action_items=resume_items,
        )

    def _build_milestones(
        self,
        total_weeks: int,
        weekly_hours: int,
        core_missing: List[str],
        optional_missing: List[str],
        role: CareerRole,
        verdict: CareerVerdict,
    ) -> List[BlueprintMilestone]:
        # Divide weeks across 4 structured phases
        w1 = max(1, int(total_weeks * 0.30))
        w2 = max(1, int(total_weeks * 0.30))
        w3 = max(1, int(total_weeks * 0.25))
        w4 = max(1, total_weeks - (w1 + w2 + w3))

        projects = ROLE_PROJECT_BLUEPRINTS.get(role.role_name, DEFAULT_PROJECTS)
        p1_project = projects[0] if len(projects) > 0 else DEFAULT_PROJECTS[0]
        p2_project = projects[1] if len(projects) > 1 else DEFAULT_PROJECTS[1]

        m1 = BlueprintMilestone(
            phase_number=1,
            phase_name="Phase 1: Core Technical Foundations",
            duration_weeks=w1,
            estimated_hours=w1 * weekly_hours,
            focus_skills=core_missing[:3] if core_missing else role.required_skills[:3],
            key_objectives=[
                f"Master core syntax and paradigms in {', '.join(core_missing[:2]) if core_missing else role.required_skills[0]}.",
                "Solve targeted problem sets and implement foundational data transformations.",
                "Build isolated mini-exercises demonstrating syntax mastery on GitHub.",
            ],
            milestone_deliverable="Complete foundational coding challenges and repository of core concepts.",
            suggested_project="",
        )

        m2 = BlueprintMilestone(
            phase_number=2,
            phase_name="Phase 2: Applied Tooling & Frameworks",
            duration_weeks=w2,
            estimated_hours=w2 * weekly_hours,
            focus_skills=(core_missing[3:] + optional_missing[:2]) if len(core_missing) > 3 else (optional_missing[:3] or role.preferred_skills[:2]),
            key_objectives=[
                f"Learn production frameworks and libraries used in {role.domain}.",
                "Implement database schemas, API connections, and configuration management.",
                "Integrate version control and clean architectural patterns.",
            ],
            milestone_deliverable=f"Working prototype for: {p1_project.split(':')[0]}",
            suggested_project=p1_project,
        )

        m3 = BlueprintMilestone(
            phase_number=3,
            phase_name="Phase 3: Production Portfolio Projects",
            duration_weeks=w3,
            estimated_hours=w3 * weekly_hours,
            focus_skills=optional_missing[2:] if len(optional_missing) > 2 else [role.domain, "System Integration"],
            key_objectives=[
                "Build an end-to-end, showcase-grade project that recruiters can test live.",
                "Implement robust error handling, automated tests, and containerization.",
                "Write comprehensive README with architecture diagram and performance metrics.",
            ],
            milestone_deliverable=f"Production capstone project: {p2_project.split(':')[0]}",
            suggested_project=p2_project,
        )

        m4 = BlueprintMilestone(
            phase_number=4,
            phase_name="Phase 4: Placement Sprints & Interview Readiness",
            duration_weeks=w4,
            estimated_hours=w4 * weekly_hours,
            focus_skills=["Technical Interviews", "System Design / Architecture", "Behavioral Alignment"],
            key_objectives=[
                f"Practice live coding and domain problem solving aligned with {role.role_name} hiring rounds.",
                "Conduct mock interviews covering resume projects, trade-offs, and technical edge cases.",
                "Refine portfolio demonstration and execute targeted application strategy.",
            ],
            milestone_deliverable="Polished resume, deployed portfolio, and 20+ tracked applications.",
            suggested_project="",
        )

        return [m1, m2, m3, m4]

    @staticmethod
    def _build_portfolio_strategy(role: CareerRole, verdict: CareerVerdict) -> List[str]:
        items = []
        if role.portfolio_required == "Yes" or verdict.portfolio_required == "Yes":
            items.append("Mandatory Live Portfolio: A public GitHub profile with at least 2 pinned showcase repositories.")
        else:
            items.append("Recommended Showcase: A clean GitHub profile highlighting code quality and problem solving.")

        items.extend([
            "Quantified Impact: Structure project descriptions using the STAR framework (Situation, Task, Action, Result) with measurable metrics.",
            "Live Demos: Deploy web apps or models to Streamlit Cloud, Render, Hugging Face Spaces, or AWS for one-click reviewer testing.",
            "Clean Architecture: Include unit tests, modular directory structure, and clean README documentation.",
        ])
        return items

    @staticmethod
    def _build_interview_strategy(role: CareerRole, user: CareerIdentity) -> List[str]:
        strategies = []
        if role.coding_intensity >= 3:
            strategies.append("Data Structures & Algorithms: Practice medium-difficulty problems on Arrays, Strings, Hash Maps, and Binary Trees.")
        else:
            strategies.append("Domain Problem Solving: Focus on SQL queries, practical case scenarios, and data modeling trade-offs.")

        if role.mathematics_intensity >= 3:
            strategies.append("Quantitative Foundations: Review Linear Algebra, Probability, Statistics, and Hypothesis Testing fundamentals.")

        if role.communication_intensity >= 3:
            strategies.append("Stakeholder Communication: Prepare clear explanations of technical trade-offs for non-technical stakeholders.")

        strategies.append(f"Mock Interviews: Run 3-5 simulated interview rounds focusing on {role.role_name} technical questions.")
        return strategies

    @staticmethod
    def _build_resume_action_items(role: CareerRole, core_missing: List[str], verdict: CareerVerdict) -> List[str]:
        items = [
            f"Headline Target: Position your profile headline explicitly toward '{role.role_name}'.",
            "Technical Skills Section: Group skills logically into Languages, Frameworks, Databases, and Tools.",
        ]
        if core_missing:
            items.append(f"Priority Focus: Highlight active development of {', '.join(core_missing[:3])} through hands-on projects.")
        if verdict.strengths:
            items.append(f"Leverage Verified Strengths: Emphasize '{verdict.strengths[0]}' in your summary statement.")
        return items
