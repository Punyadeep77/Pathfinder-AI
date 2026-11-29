"""Empirical Salary Prediction Engine using Machine Learning.

Trained on real Indian job market observations (tech jobs and fresher postings).
Provides empirical compensation estimates, percentile intervals, and model confidence.
"""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any, Optional, Sequence
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import sklearn

from config.logging_config import get_logger
from config.settings import BASE_DIR, PROCESSED_DATA_DIR
from src.exceptions.pipeline_exceptions import ETLError

logger = get_logger(__name__)

DEFAULT_MODEL_PATH = PROCESSED_DATA_DIR / "salary_predictor_model.joblib"
DEFAULT_FEATURES_PATH = PROCESSED_DATA_DIR / "market_salary_features.csv"


@dataclass(frozen=True)
class SalaryPredictionResult:
    """Structured result of empirical ML salary inference."""
    role_name: str
    predicted_salary_lpa: float | None
    salary_min_lpa: float | None
    salary_max_lpa: float | None
    baseline_salary_lpa: float | None
    model_name: str
    confidence: str
    experience_years: float
    recognized_skills: list[str]
    training_sample_count: int = 0
    benchmark_mae_lpa: float | None = None


class BaselineMedianPredictor:
    """Domain-informed baseline: predicts median salary by (role_name, experience_tier)."""

    def __init__(self):
        self.medians: dict[tuple[str, str], float] = {}
        self.role_medians: dict[str, float] = {}
        self.global_median: float = 7.0

    @staticmethod
    def _get_tier(exp: float) -> str:
        if exp <= 1.0:
            return "Fresher"
        if exp <= 3.0:
            return "Junior"
        if exp <= 6.0:
            return "Mid"
        return "Senior"

    def fit(self, df: pd.DataFrame) -> "BaselineMedianPredictor":
        working = df.copy()
        working["exp_tier"] = working["experience_years"].apply(self._get_tier)
        self.medians = working.groupby(["role_name", "exp_tier"])["salary_lpa"].median().to_dict()
        self.role_medians = working.groupby("role_name")["salary_lpa"].median().to_dict()
        self.global_median = float(working["salary_lpa"].median())
        return self

    def predict_one(self, role_name: str, experience_years: float) -> float:
        tier = self._get_tier(experience_years)
        if (role_name, tier) in self.medians:
            return float(self.medians[(role_name, tier)])
        if role_name in self.role_medians:
            return float(self.role_medians[role_name])
        return self.global_median


class SalaryPredictor:
    """Predictive ML pipeline for candidate compensation estimation."""

    def __init__(self, model_type: str = "random_forest"):
        self.model_type = model_type
        self.pipeline: Optional[Pipeline] = None
        self.baseline = BaselineMedianPredictor()
        self.is_fitted: bool = False
        self.training_roles: set[str] = set()
        self.training_role_counts: dict[str, int] = {}
        self.vocabulary_: set[str] = set()
        self.sklearn_version = sklearn.__version__
        self.benchmark_mae_lpa: float | None = None

    @staticmethod
    def _build_preprocessor() -> ColumnTransformer:
        return ColumnTransformer(
            transformers=[
                ("cat", OneHotEncoder(handle_unknown="ignore"), ["role_name", "city", "source"]),
                ("num", StandardScaler(), ["experience_years"]),
                ("text", TfidfVectorizer(max_features=120, token_pattern=r"(?u)\b\w+\b"), "skills_text"),
            ]
        )

    def fit(self, df: pd.DataFrame) -> "SalaryPredictor":
        """Fit the ML model and baseline on cleaned salary features."""
        required = {"role_name", "experience_years", "city", "skills_text", "salary_lpa", "source"}
        missing = required - set(df.columns)
        if missing:
            raise ETLError(f"Training data missing required columns: {sorted(missing)}")

        X = df[["role_name", "experience_years", "city", "skills_text", "source"]]
        y = df["salary_lpa"].values

        self.baseline.fit(df)
        self.training_roles = set(df["role_name"].unique())
        self.training_role_counts = df["role_name"].value_counts().to_dict()

        preprocessor = self._build_preprocessor()
        if self.model_type == "ridge":
            regressor = Ridge(alpha=1.0)
        else:
            regressor = RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                min_samples_split=4,
                random_state=42,
                n_jobs=-1,
            )

        self.pipeline = Pipeline([
            ("prep", preprocessor),
            ("reg", regressor),
        ])

        self.pipeline.fit(X, y)
        self.is_fitted = True

        # Extract fitted vocabulary for feature confidence assessment
        try:
            tfidf = self.pipeline.named_steps["prep"].named_transformers_["text"]
            self.vocabulary_ = set(tfidf.get_feature_names_out())
        except Exception:
            self.vocabulary_ = set()

        logger.info(f"Fitted SalaryPredictor ({self.model_type}) on {len(df)} samples.")
        return self

    def predict_profile(
        self,
        role_name: str,
        skills: Sequence[str] | dict[str, Any] | set[str],
        experience_years: float = 0.0,
        city: str = "Bangalore",
    ) -> SalaryPredictionResult:
        """Predict market salary for a given profile."""
        if isinstance(skills, dict):
            raw_skills = list(skills.keys())
        elif isinstance(skills, (set, list, tuple)):
            raw_skills = list(skills)
        else:
            raw_skills = [str(skills)]

        clean_tokens = [re.sub(r"\s+", " ", s).strip().lower() for s in raw_skills if s]
        skills_text = ", ".join(clean_tokens)

        if not self.is_fitted or self.pipeline is None or role_name not in self.training_roles:
            return SalaryPredictionResult(
                role_name=role_name,
                predicted_salary_lpa=None,
                salary_min_lpa=None,
                salary_max_lpa=None,
                baseline_salary_lpa=None,
                model_name="No model evidence",
                confidence="Insufficient data",
                experience_years=experience_years,
                recognized_skills=clean_tokens[:5],
                training_sample_count=self.training_role_counts.get(role_name, 0),
                benchmark_mae_lpa=self.benchmark_mae_lpa,
            )

        base_sal = round(self.baseline.predict_one(role_name, experience_years), 2)

        input_df = pd.DataFrame([{
            "role_name": role_name,
            "experience_years": float(experience_years),
            "city": city,
            "skills_text": skills_text,
            "source": "candidate_profile",
        }])

        pred_val = float(self.pipeline.predict(input_df)[0])
        pred_val = max(1.5, round(pred_val, 2))

        # Determine confidence level
        role_known = role_name in self.training_roles
        recognized = [s for s in clean_tokens if any(w in self.vocabulary_ for w in s.split())]
        skill_coverage = len(recognized) / max(1, len(clean_tokens))

        sample_count = self.training_role_counts.get(role_name, 0)
        if sample_count < 30:
            confidence = "Low"
            spread = 0.35
        elif role_known and skill_coverage >= 0.5:
            confidence = "High"
            spread = 0.18
        elif role_known or skill_coverage >= 0.3:
            confidence = "Medium"
            spread = 0.25
        else:
            confidence = "Low"
            spread = 0.35

        min_sal = max(1.0, round(pred_val * (1.0 - spread), 2))
        max_sal = round(pred_val * (1.0 + spread), 2)

        return SalaryPredictionResult(
            role_name=role_name,
            predicted_salary_lpa=pred_val,
            salary_min_lpa=min_sal,
            salary_max_lpa=max_sal,
            baseline_salary_lpa=base_sal,
            model_name=f"Random Forest ({self.model_type})",
            confidence=confidence,
            experience_years=experience_years,
            recognized_skills=recognized,
            training_sample_count=sample_count,
            benchmark_mae_lpa=self.benchmark_mae_lpa,
        )

    def save(self, file_path: Path = DEFAULT_MODEL_PATH) -> None:
        """Serialize fitted model to disk."""
        if not self.is_fitted:
            raise ValueError("Cannot save an unfitted model.")
        file_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, file_path)
        logger.info(f"Saved SalaryPredictor model to {file_path}")

    @classmethod
    def load_or_train(
        cls,
        model_path: Path = DEFAULT_MODEL_PATH,
        features_path: Path = DEFAULT_FEATURES_PATH,
    ) -> "SalaryPredictor":
        """Load cached model from disk, or train from features if not yet saved."""
        if model_path.exists():
            try:
                loaded = joblib.load(model_path)
                if (
                    isinstance(loaded, cls)
                    and loaded.is_fitted
                    and getattr(loaded, "sklearn_version", None) == sklearn.__version__
                ):
                    loaded.benchmark_mae_lpa = cls._benchmark_mae()
                    return loaded
                logger.warning("Cached salary model is stale or built with a different scikit-learn version. Retraining...")
            except Exception as e:
                logger.warning(f"Could not load cached model: {e}. Retraining...")

        predictor = cls(model_type="random_forest")
        if features_path.exists():
            df = pd.read_csv(features_path)
        else:
            from src.ml.data_loader import prepare_salary_features
            df = prepare_salary_features()

        predictor.fit(df)
        predictor.benchmark_mae_lpa = cls._benchmark_mae()
        try:
            predictor.save(model_path)
        except Exception as e:
            logger.warning(f"Could not cache trained model: {e}")

        return predictor

    @staticmethod
    def _benchmark_mae() -> float | None:
        report_path = PROCESSED_DATA_DIR / "ml_benchmark_report.json"
        if not report_path.exists():
            return None
        try:
            import json
            report = json.loads(report_path.read_text(encoding="utf-8"))
            # Prefer the role-held-out result when it is available: it is the
            # conservative error estimate for a role that was absent from a
            # validation fold. Older reports retain the original flat schema.
            summary = report.get("group_by_role_cv", report)
            return float(summary["models"]["Random Forest Regressor (100 Trees)"]["mae_mean_lpa"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            logger.warning("Could not read salary-model benchmark error: %s", error)
            return None
