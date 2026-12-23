# AI-MARKX — Data Science and Machine Learning Platform

AI-MARKX is a Django-based retail customer analytics platform. It transforms raw Online Retail transaction CSV data into
cleaned transaction records, customer-level analytical features, statistical summaries and predictive model inputs.

## Project workflow

```text
Raw transaction CSV
        |
        v
Data Wrangling
  - duplicate detection
  - missing CustomerID handling
  - cancelled invoice removal
  - invalid quantity / price / date handling
        |
        v
Exploratory Data Analysis
  - descriptive statistics
  - country and product analysis
  - customer feature correlations
  - visual summaries
        |
        v
Data Preprocessing / Feature Engineering
  - Recency, Frequency, Monetary
  - product diversity
  - average spend and category proportions
  - model-ready customer dataset
        |
        +---------------------------+
        |                           |
        v                           v
Data Science Evaluation       ML Data Import
  - classification              - Customer records
  - regression                  - model artifacts
                                 - PCA / LDA projections
                                 - predictions
                                 - reinforcement learning
```

## Module responsibilities

### Data Science — `src/services/ds/`

- Dataset quality inspection and reproducible transaction cleaning.
- Exploratory Data Analysis (EDA), descriptive statistics and charts.
- Customer feature engineering and preprocessing.
- Classification evaluation: Logistic Regression and Random Forest Classifier.
- Regression evaluation: Linear Regression and Random Forest Regressor.
- Held-out test-set metrics, confusion matrix and actual-versus-predicted previews.

### Machine Learning — `src/services/ml/`

- Customer data persistence and customer-level pages.
- Trained model artifacts and prediction records.
- Model training and inference workflows.
- Existing PCA/LDA projection workflow.
- Reinforcement-learning workflows (Q-Learning and DQN).

PCA and LDA are data-science techniques that are also used in machine-learning pipelines. AI-MARKX keeps one canonical
PCA/LDA implementation in the existing ML workflow because its saved transformations and projections are coupled to the
ML Customer records and model artifacts. The Data Science overview links to that shared implementation rather than
maintaining a second copy that could produce inconsistent projections.

## Data contract

The canonical raw dataset is `data/OnlineRetail.csv`. It must contain these columns:

- `InvoiceNo`
- `StockCode`
- `Description`
- `Quantity`
- `InvoiceDate`
- `UnitPrice`
- `CustomerID`
- `Country`

The Data Science service currently also accepts `data/cleaned_data.csv` as a fallback. It expects the raw Online Retail
column names even when that fallback filename is used.

## Data and database lifecycle

- CSV files are the source for transaction data and can be replaced with a newly prepared dataset.
- The Django database stores application records such as users, ML customers, model artifacts and predictions.
- The Data Science module currently does not define its own database models and does not require DS-specific migrations.
- On an intentionally fresh database, run the existing project migrations to create all application tables, then import
  the new CSV through the ML dataset upload page to populate the ML Customer table.
- The existing ML upload view deletes and rebuilds the Customer table contents during import. Use it only when a
  replacement import is intended.

## Current routes

| Area                      | Route                 |
|---------------------------|-----------------------|
| Data Science overview     | `/ds/`                |
| Data wrangling            | `/ds/wrangling/`      |
| EDA                       | `/ds/eda/`            |
| Preprocessing             | `/ds/preprocessing/`  |
| Classification evaluation | `/ds/classification/` |
| Regression evaluation     | `/ds/regression/`     |
| ML dashboard              | `/ml/dashboard/`      |
| ML dataset upload         | `/ml/upload/`         |
| Run PCA/LDA               | `/ml/run-pca-lda/`    |
| PCA/LDA results           | `/ml/pca-lda/`        |

## Setup after replacing the database

```powershell
py manage.py check
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

Run `py manage.py makemigrations` only after changing Django model definitions. A fresh database does not require
deleting or recreating migration files. Keep the existing migrations for the accounts, users, analytics and ML apps.

For PCA/LDA, the current ML implementation expects `models/scaler.pkl`, `models/pca_model.pkl` and
`models/lda_model.pkl`. Those artifacts must be generated from the compatible preprocessing workflow before running the
PCA/LDA page.
