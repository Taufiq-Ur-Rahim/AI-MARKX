# AI-MARKX — Data Science and Machine Learning Platform

## Project Overview

AI-MARKX is a Django-based customer analytics platform that integrates Data Science, Machine Learning, customer
segmentation, predictive analytics, and reinforcement learning using the Online Retail dataset.

The project transforms raw retail transaction data into meaningful customer insights through data cleaning,
preprocessing, exploratory analysis, feature engineering, statistical analysis, and predictive modeling.

## 1. Previously Implemented Work

### Data Management and Wrangling

- Online Retail dataset integration.
- Missing CustomerID handling.
- Removal of cancelled transactions.
- Removal of invalid quantities and prices.
- Invoice date conversion.
- Total transaction value calculation.
- Customer-level data aggregation.
- RFM feature engineering (Recency, Frequency, Monetary).
- Product diversity and category-spending features.

### Machine Learning

- Logistic Regression classification.
- Neural Network classification.
- Random Forest classification artifacts.
- Linear Regression.
- Neural Network regression.
- PCA and LDA dimensionality reduction.
- StandardScaler preprocessing.
- Train, validation and test dataset splitting.
- Classification performance evaluation.
- Confusion matrix calculations.
- Accuracy, Precision, Recall and F1-score.
- Regression evaluation using MSE, RMSE and R².

### Reinforcement Learning

- K-Means customer-state grouping.
- Q-Learning.
- Deep Q-Network (DQN).
- Reward calculation.
- Customer marketing recommendations.
- Marketing action analysis.

### Django Application

- Customer management.
- ML model artifact management.
- Customer prediction records.
- Training logs.
- ML dashboard.
- Customer analytics and reports.
- Model management and prediction interfaces.

## 2. Newly Implemented Data Science Module

A dedicated Data Science module has been introduced within the existing Django architecture.

### Exploratory Data Analysis (EDA)

- Dataset overview.
- Descriptive statistics.
- Country-wise transaction analysis.
- Product-wise analysis.
- Customer feature correlation.
- Data distribution visualizations.
- Category-spending analysis.

### Data Wrangling

- Duplicate detection and removal.
- Missing-value analysis.
- Cancelled transaction removal.
- Invalid-value handling.
- Data filtering and cleaning.
- Transaction aggregation.
- Cleaned dataset inspection.

### Data Preprocessing

- Customer feature engineering.
- RFM analysis.
- Missing-value handling.
- Feature selection.
- Standardization and scaling.
- Train/test splitting.
- Model-ready dataset preparation.

### Classification Evaluation

- Logistic Regression.
- Random Forest Classifier.
- Confusion Matrix.
- True Positive (TP).
- True Negative (TN).
- False Positive (FP).
- False Negative (FN).
- Accuracy.
- Precision.
- Recall.
- Specificity.
- F1-score.
- ROC-AUC.
- Per-class classification reports.

### Regression Evaluation

- Linear Regression.
- Random Forest Regression.
- Mean Absolute Error (MAE).
- Mean Squared Error (MSE).
- Root Mean Squared Error (RMSE).
- R² Score.
- Actual versus predicted value comparison.

## 3. Architecture

The application maintains separate but interconnected modules:

- `src/services/ds/` — Data Science operations and evaluation.
- `src/services/ml/` — Machine Learning models and predictions.
- `src/services/analytics/` — Analytics functionality.
- `src/services/users/` — User management.

The Data Science module reuses existing ML feature-engineering functionality without replacing the original ML
implementation.

## 4. Data Integrity

Existing customer records, trained model artifacts, prediction records, datasets and notebooks are retained.

The new Data Science evaluation workflows operate on the existing transaction dataset and do not require additional
database tables.

## 5. Overall Objective

The objective of AI-MARKX is to demonstrate an integrated Data Science and Machine Learning workflow, starting from raw
data acquisition and preparation through exploratory analysis, feature engineering, predictive modeling, performance
evaluation and customer-oriented recommendations.