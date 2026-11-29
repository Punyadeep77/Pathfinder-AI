# Pathfinder AI — Machine Learning Benchmark Report

## Empirical Model Evaluation: Salary & Compensation Prediction

- **Dataset Sample Size**: 2829 observations (Indian Tech Job Market 2026 & Fresher Salary 2025)
- **Validation Strategy**: Shuffled KFold on deduplicated feature rows
- **Target Variable**: Annual Compensation in LPA (Lakhs Per Annum)

## Row-wise validation

| Model | Mean Absolute Error (MAE) | Root Mean Squared Error (RMSE) | R² Score | Error Reduction vs Baseline |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline (Role + Tier Median)** | 5.25 ± 0.22 LPA | 7.55 ± 0.28 LPA | 0.391 | Baseline |
| **Ridge Regression (Linear L2)** | 5.03 ± 0.24 LPA | 6.87 ± 0.34 LPA | 0.495 | -9.0% |
| **Random Forest Regressor (100 Trees)** | 4.70 ± 0.16 LPA | 6.50 ± 0.25 LPA | 0.548 | -13.9% |

### Key Findings for Project Report & Defense

1. **Baseline Validity**: The domain-informed median lookup provides an initial baseline ($R^2 = 0.391$).
2. **Linear Modeling**: Regularized Ridge regression uses role, city, source, experience, and skill TF-IDF features ($R^2 = 0.495$).
3. **Scope and selection bias**: The posting source is weighted toward experienced data roles, while the fresher source is entry-level. `source` is included as a feature, and estimates are shown only for role families observed in training; they are not a salary guarantee.
4. **Data preparation**: Exact duplicate feature rows are removed before evaluation. Salaries retain the 150 LPA plausibility cap and are winsorized at the training set's 99th percentile.


## Role-held-out validation

- **Dataset Sample Size**: 2829 observations (Indian Tech Job Market 2026 & Fresher Salary 2025)
- **Validation Strategy**: GroupKFold by role_name (held-out roles)
- **Target Variable**: Annual Compensation in LPA (Lakhs Per Annum)

### Benchmark Results

| Model | Mean Absolute Error (MAE) | Root Mean Squared Error (RMSE) | R² Score | Error Reduction vs Baseline |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline (Role + Tier Median)** | 8.01 ± 1.08 LPA | 10.12 ± 1.73 LPA | -0.232 | Baseline |
| **Ridge Regression (Linear L2)** | 5.12 ± 0.62 LPA | 6.93 ± 0.84 LPA | 0.419 | -31.5% |
| **Random Forest Regressor (100 Trees)** | 5.06 ± 0.57 LPA | 6.90 ± 0.91 LPA | 0.426 | -31.8% |

### Key Findings for Project Report & Defense

1. **Baseline Validity**: The domain-informed median lookup provides an initial baseline ($R^2 = -0.232$).
2. **Linear Modeling**: Regularized Ridge regression uses role, city, source, experience, and skill TF-IDF features ($R^2 = 0.419$).
3. **Scope and selection bias**: The posting source is weighted toward experienced data roles, while the fresher source is entry-level. `source` is included as a feature, and estimates are shown only for role families observed in training; they are not a salary guarantee.
4. **Data preparation**: Exact duplicate feature rows are removed before evaluation. Salaries retain the 150 LPA plausibility cap and are winsorized at the training set's 99th percentile.


## Interpretation
Role-held-out scores test roles absent from training and are the more conservative generalization estimate. Salary predictions remain supportive display evidence only; they never affect a recommendation or verdict.
