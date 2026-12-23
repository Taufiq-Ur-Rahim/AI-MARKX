# AI-MARKX — Data Science and Machine Learning Project Summary

## Project overview

AI-MARKX is a Django-based customer analytics platform built around the Online Retail transaction dataset. The application combines data preparation, customer-level feature engineering, exploratory analysis, machine learning experiments, customer predictions, and reinforcement-learning-based marketing recommendations.

## Work implemented before the Data Science module

### Dataset and data preparation
- Uses the Online Retail transaction dataset (`data/OnlineRetail.csv`).
- Existing preprocessing notebook removes transactions without CustomerID, cancelled invoices, and rows with non-positive Quantity or UnitPrice.
- Converts InvoiceDate to datetime and calculates TotalPrice.
- Engineers customer-level Recency, Frequency, Monetary, product diversity, average spend, and product-category spend percentages.
- Stores intermediate outputs such as `cleaned_data.csv`, `customer_features.csv`, RFM datasets, PCA/LDA projections, classification results, regression results, and marketing recommendations.

### Existing analysis and machine learning
- PCA and LDA dimensionality-reduction workflow with scaling and train/validation/test splitting.
- Classification experiments, including Logistic Regression and neural-network / Random Forest model artifacts.
- Regression experiments, including Linear Regression and neural-network model artifacts.
- Confusion-matrix and classification-metric calculations exist in the notebooks.
- Reinforcement learning experiments include K-Means state grouping, Q-Learning and Deep Q-Network (DQN), with marketing-action recommendations.
- Django customer management, model artifact records, prediction records, training logs, ML dashboard, model pages, customer pages and reports are already present.

### Existing saved experiment results
- `data/classification_results.csv` contains previously saved classification metrics (Accuracy, Precision, Recall and F1-score).
- `data/regression_results.csv` contains previously saved MSE, RMSE and R² results.
- These CSV values are historical experiment outputs. They should not be presented as the result of a newly run evaluation unless the corresponding experiment is rerun.

## Data Science module added in this package

The new `src/services/ds` module adds a separate Data Science workspace while retaining the existing ML module.

- **Dataset overview:** transaction counts, customer counts, dataset dimensions and missing-cell overview.
- **Data wrangling:** duplicate removal, missing CustomerID handling, cancelled-invoice removal, invalid quantity/price removal, invalid date handling, sequential row counts, missing-value report and cleaned-data preview.
- **Exploratory Data Analysis:** descriptive statistics, top countries, top products, customer-feature correlations, transaction distribution chart and category-spend chart.
- **Data preprocessing:** reuse of the existing ML customer-feature engineering utility, RFM features, category-spend percentages, train/test preparation and a summary of missing engineered features.
- **Classification evaluation:** Logistic Regression and Random Forest Classifier; dynamically calculated confusion matrix (TN, FP, FN, TP), accuracy, precision, recall, F1-score, specificity, ROC-AUC when available, and per-class report.
- **Regression evaluation:** Linear Regression and Random Forest Regressor; dynamically calculated MAE, MSE, RMSE and R², with actual-versus-predicted sample rows.

The new evaluation pages use a reproducible 80/20 train/test split (`random_state=42`). Classification defines the high-value class as customers at or above the 80th percentile of Monetary value, consistent with the existing project definition. Monetary and Avg Spend are excluded from classification input features; Spend percentages and Avg Spend are excluded from regression features to avoid target leakage.

## Data and database safety

- The Data Science module reads the existing `data/OnlineRetail.csv` dataset (and can fall back to `data/cleaned_data.csv`).
- It reuses `src.services.ml.notebook_utils.create_customer_features()`.
- It does not create new database tables or require migrations.
- It does not delete or overwrite existing Customer, ModelArtifact, MLPrediction or TrainingLog records.
- Existing notebooks, model files and ML routes are retained.

## Integration notes

- Add `include('src.services.ds.urls')` to `root/urls.py`.
- Add the Data Science menu block from `INTEGRATION_PATCHES.md` to `templates/include/sidebar.html`.
- Existing `requirements.txt` already includes pandas and scikit-learn, so no additional package is required for these features.

## Known follow-up improvements

- Replace hardcoded absolute Windows paths in older notebooks with project-relative paths.
- Review hardcoded metric dictionaries in existing ML model-loading views and populate them from actual held-out predictions or saved experiment results.
- Add automated Django integration tests and verify all pages against the local database and installed dependency versions.
- Consider adding persisted dataset versions and experiment history if users need to retain every Data Science run.
