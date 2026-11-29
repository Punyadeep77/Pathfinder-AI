"""Empirical Model Evaluation and Benchmarking Suite.

Conducts rigorous K-fold cross-validation comparing:
1. Domain-Informed Baseline (Role + Experience Tier Median)
2. Regularized Linear Model (Ridge Regression)
3. Non-linear Ensemble (Random Forest Regressor)

Calculates MAE, RMSE, and R² to demonstrate empirical value for project reporting.
"""

import json
from pathlib import Path
from typing import Any, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold, KFold

from config.logging_config import get_logger
from config.settings import BASE_DIR, PROCESSED_DATA_DIR
from src.ml.salary_predictor import BaselineMedianPredictor, SalaryPredictor

logger = get_logger(__name__)

DEFAULT_FEATURES_PATH = PROCESSED_DATA_DIR / "market_salary_features.csv"
DEFAULT_BENCHMARK_JSON = PROCESSED_DATA_DIR / "ml_benchmark_report.json"
DEFAULT_BENCHMARK_MD = BASE_DIR / "docs" / "ML_BENCHMARK.md"


def evaluate_models_cv(
    df: pd.DataFrame,
    n_splits: int = 5,
    random_state: int = 42,
) -> dict[str, Any]:
    """Run row-wise cross validation after removing exact duplicate feature rows."""
    df = df.drop_duplicates().reset_index(drop=True)
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    return _evaluate_model_splits(
        df,
        kf.split(df),
        n_splits=n_splits,
        validation_strategy="Shuffled KFold on deduplicated feature rows",
    )


def evaluate_models_grouped_cv(
    df: pd.DataFrame,
    n_splits: int = 5,
) -> dict[str, Any]:
    """Evaluate role generalization with each validation role held out of training."""
    df = df.drop_duplicates().reset_index(drop=True)
    groups = df["role_name"]
    group_count = groups.nunique()
    if group_count < 2:
        raise ValueError("Group-aware CV requires at least two distinct role_name values")
    if n_splits > group_count:
        raise ValueError(
            f"Group-aware CV requested {n_splits} folds but only {group_count} role groups exist"
        )
    splitter = GroupKFold(n_splits=n_splits)
    return _evaluate_model_splits(
        df,
        splitter.split(df, groups=groups),
        n_splits=n_splits,
        validation_strategy="GroupKFold by role_name (held-out roles)",
        group_count=group_count,
    )


def _evaluate_model_splits(
    df: pd.DataFrame,
    splits,
    n_splits: int,
    validation_strategy: str,
    group_count: int | None = None,
) -> dict[str, Any]:
    """Score the three fixed models over already-defined validation splits."""
    X = df[["role_name", "experience_years", "city", "skills_text", "source"]]
    y = df["salary_lpa"].values

    results: dict[str, dict[str, list[float]]] = {
        "Baseline (Role + Tier Median)": {"mae": [], "rmse": [], "r2": []},
        "Ridge Regression (Linear L2)": {"mae": [], "rmse": [], "r2": []},
        "Random Forest Regressor (100 Trees)": {"mae": [], "rmse": [], "r2": []},
    }

    for train_idx, val_idx in splits:
        train_df, val_df = df.iloc[train_idx], df.iloc[val_idx]
        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        # 1. Baseline
        baseline = BaselineMedianPredictor().fit(train_df)
        base_preds = np.array([
            baseline.predict_one(row["role_name"], row["experience_years"])
            for _, row in val_df.iterrows()
        ])
        results["Baseline (Role + Tier Median)"]["mae"].append(mean_absolute_error(y_val, base_preds))
        results["Baseline (Role + Tier Median)"]["rmse"].append(root_mean_squared_error(y_val, base_preds))
        results["Baseline (Role + Tier Median)"]["r2"].append(r2_score(y_val, base_preds))

        # 2. Ridge
        ridge = SalaryPredictor(model_type="ridge").fit(train_df)
        ridge_preds = ridge.pipeline.predict(X_val)
        results["Ridge Regression (Linear L2)"]["mae"].append(mean_absolute_error(y_val, ridge_preds))
        results["Ridge Regression (Linear L2)"]["rmse"].append(root_mean_squared_error(y_val, ridge_preds))
        results["Ridge Regression (Linear L2)"]["r2"].append(r2_score(y_val, ridge_preds))

        # 3. Random Forest
        rf = SalaryPredictor(model_type="random_forest").fit(train_df)
        rf_preds = rf.pipeline.predict(X_val)
        results["Random Forest Regressor (100 Trees)"]["mae"].append(mean_absolute_error(y_val, rf_preds))
        results["Random Forest Regressor (100 Trees)"]["rmse"].append(root_mean_squared_error(y_val, rf_preds))
        results["Random Forest Regressor (100 Trees)"]["r2"].append(r2_score(y_val, rf_preds))

    summary = {
        "dataset_sample_size": len(df),
        "cv_folds": n_splits,
        "validation_strategy": validation_strategy,
        "models": {},
    }
    if group_count is not None:
        summary["role_group_count"] = int(group_count)

    for model_name, metrics in results.items():
        summary["models"][model_name] = {
            "mae_mean_lpa": round(float(np.mean(metrics["mae"])), 3),
            "mae_std_lpa": round(float(np.std(metrics["mae"])), 3),
            "rmse_mean_lpa": round(float(np.mean(metrics["rmse"])), 3),
            "rmse_std_lpa": round(float(np.std(metrics["rmse"])), 3),
            "r2_mean": round(float(np.mean(metrics["r2"])), 3),
            "r2_std": round(float(np.std(metrics["r2"])), 3),
        }

    return summary


def format_markdown_table(summary: dict[str, Any]) -> str:
    """Format benchmark results as a GitHub-flavored Markdown document."""
    validation_strategy = summary.get(
        "validation_strategy", f"{summary['cv_folds']}-Fold cross-validation"
    )
    lines = [
        "# Pathfinder AI — Machine Learning Benchmark Report",
        "",
        "## Empirical Model Evaluation: Salary & Compensation Prediction",
        "",
        f"- **Dataset Sample Size**: {summary['dataset_sample_size']} observations (Indian Tech Job Market 2026 & Fresher Salary 2025)",
        f"- **Validation Strategy**: {validation_strategy}",
        "- **Target Variable**: Annual Compensation in LPA (Lakhs Per Annum)",
        "",
        "### Benchmark Results",
        "",
        "| Model | Mean Absolute Error (MAE) | Root Mean Squared Error (RMSE) | R² Score | Error Reduction vs Baseline |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]

    base_rmse = summary["models"]["Baseline (Role + Tier Median)"]["rmse_mean_lpa"]
    for model_name, metrics in summary["models"].items():
        mae = f"{metrics['mae_mean_lpa']:.2f} ± {metrics['mae_std_lpa']:.2f} LPA"
        rmse = f"{metrics['rmse_mean_lpa']:.2f} ± {metrics['rmse_std_lpa']:.2f} LPA"
        r2 = f"{metrics['r2_mean']:.3f}"
        diff_pct = round((base_rmse - metrics["rmse_mean_lpa"]) / base_rmse * 100, 1)
        improvement = f"-{diff_pct}%" if diff_pct > 0 else "Baseline"
        lines.append(f"| **{model_name}** | {mae} | {rmse} | {r2} | {improvement} |")

    lines.extend([
        "",
        "### Key Findings for Project Report & Defense",
        "",
        f"1. **Baseline Validity**: The domain-informed median lookup provides an initial baseline ($R^2 = {summary['models']['Baseline (Role + Tier Median)']['r2_mean']:.3f}$).",
        f"2. **Linear Modeling**: Regularized Ridge regression uses role, city, source, experience, and skill TF-IDF features ($R^2 = {summary['models']['Ridge Regression (Linear L2)']['r2_mean']:.3f}$).",
        "3. **Scope and selection bias**: The posting source is weighted toward experienced data roles, while the fresher source is entry-level. `source` is included as a feature, and estimates are shown only for role families observed in training; they are not a salary guarantee.",
        "4. **Data preparation**: Exact duplicate feature rows are removed before evaluation. Salaries retain the 150 LPA plausibility cap and are winsorized at the training set's 99th percentile.",
        "",
    ])

    return "\n".join(lines)


def format_benchmark_report(
    row_wise_summary: dict[str, Any], group_by_role_summary: dict[str, Any],
) -> str:
    """Report optimistic row-wise and stricter role-held-out estimates together."""
    row_wise = format_markdown_table(row_wise_summary)
    group_by_role = format_markdown_table(group_by_role_summary)
    group_section = group_by_role.replace(
        "# Pathfinder AI — Machine Learning Benchmark Report\n\n"
        "## Empirical Model Evaluation: Salary & Compensation Prediction\n\n",
        "## Role-held-out validation\n\n",
        1,
    )
    group_section = group_section.replace("### Benchmark Results", "### Benchmark Results", 1)
    return "\n".join([
        row_wise.replace("### Benchmark Results", "## Row-wise validation", 1),
        "",
        group_section,
        "",
        "## Interpretation",
        "Role-held-out scores test roles absent from training and are the more conservative generalization estimate. "
        "Salary predictions remain supportive display evidence only; they never affect a recommendation or verdict.",
        "",
    ])


def generate_benchmark_report(
    features_path: Path = DEFAULT_FEATURES_PATH,
    output_json: Path = DEFAULT_BENCHMARK_JSON,
    output_md: Path = DEFAULT_BENCHMARK_MD,
) -> dict[str, Any]:
    """Execute evaluation and output both JSON and Markdown artifacts."""
    if not features_path.exists():
        from src.ml.data_loader import prepare_salary_features
        df = prepare_salary_features()
    else:
        df = pd.read_csv(features_path)

    logger.info("Executing 5-Fold ML Benchmark...")
    row_wise_summary = evaluate_models_cv(df, n_splits=5)
    group_by_role_summary = evaluate_models_grouped_cv(df, n_splits=5)
    summary = {
        "row_wise_cv": row_wise_summary,
        "group_by_role_cv": group_by_role_summary,
    }

    # Save JSON
    output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Save Markdown
    output_md.parent.mkdir(parents=True, exist_ok=True)
    md_text = format_benchmark_report(row_wise_summary, group_by_role_summary)
    with open(output_md, "w", encoding="utf-8") as f:
        f.write(md_text)

    logger.info(f"Saved benchmark report to {output_json} and {output_md}")
    return summary


if __name__ == "__main__":
    generate_benchmark_report()
