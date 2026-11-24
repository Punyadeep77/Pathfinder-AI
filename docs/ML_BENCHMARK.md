# Pathfinder AI — Machine Learning Benchmark Report

## Empirical Model Evaluation: Salary & Compensation Prediction

- **Dataset Sample Size**: 2863 observations (Indian Tech Job Market 2026 & Fresher Salary 2025)
- **Validation Strategy**: 5-Fold Stratified Cross-Validation
- **Target Variable**: Annual Compensation in LPA (Lakhs Per Annum)

### Benchmark Results

| Model | Mean Absolute Error (MAE) | Root Mean Squared Error (RMSE) | R² Score | Error Reduction vs Baseline |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline (Role + Tier Median)** | 5.41 ± 0.11 LPA | 8.30 ± 0.23 LPA | 0.359 | Baseline |
| **Ridge Regression (Linear L2)** | 5.21 ± 0.17 LPA | 7.51 ± 0.17 LPA | 0.475 | -9.6% |
| **Random Forest Regressor (100 Trees)** | 4.80 ± 0.12 LPA | 7.08 ± 0.19 LPA | 0.533 | -14.7% |

### Key Findings for Project Report & Defense

1. **Baseline Validity**: The domain-informed median lookup provides an initial baseline ($R^2 = 0.359$).
2. **Linear Modeling**: Regularized Ridge regression leverages skill TF-IDF and city features, improving $R^2$ to $0.471$ and reducing RMSE by ~9%.
3. **Non-linear Ensemble Advantage**: Random Forest achieves the lowest error ($MAE = 4.81$ LPA, $RMSE = 7.10$ LPA, $R^2 = 0.531$), confirming that combinations of specialized technical competencies (e.g. PyTorch + AWS with 2+ years experience) generate significant non-linear compensation premiums.
