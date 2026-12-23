# AI-MARKX refresh — installation and data workflow

This patch fixes the malformed Classification and Regression `<option>` tags, replaces the duplicated/broken EDA
JavaScript blocks with one valid `{% block js %}`, and adds the missing `heading` and `subheading` blocks to the shared
base template. The Data Science overview includes working named links for every DS page and links to the existing ML
PCA/LDA workflow.

## Files in this patch

Copy the folder structure into the project root and overwrite these files:

- `templates/base.html`
- `src/services/ds/templates/ds/dashboard.html`
- `src/services/ds/templates/ds/eda.html`
- `src/services/ds/templates/ds/classification.html`
- `src/services/ds/templates/ds/regression.html`

The existing `root/urls.py`, `root/settings.py`, `src/services/ds/urls.py`, `src/services/ds/views.py`, and sidebar
already register and expose the DS routes in the latest repository. Do not duplicate those entries.

## Data Science / Machine Learning responsibility split

- **Data Science:** raw CSV inspection, data wrangling, EDA, feature engineering, preprocessing and reproducible model
  evaluation.
- **Machine Learning:** customer records imported from the prepared CSV, persisted model artifacts, prediction records,
  model training interfaces and reinforcement learning.
- **PCA/LDA:** keep one canonical implementation in the existing ML workflow for now because its current results are
  stored against the ML `Customer` records and its saved scaler/PCA/LDA artifacts. The DS overview links directly to
  that implementation instead of creating a second, conflicting PCA/LDA implementation. The underlying techniques are
  part of the wider data-science workflow, but the project should not maintain two independent versions of the same
  projection pipeline.

## Fresh database and CSV setup

1. Back up nothing from the old database if you intentionally want a clean start; remove the local SQLite database only
   after confirming the path in `root/settings.py`.
2. Keep `data/OnlineRetail.csv` as the canonical raw transaction CSV. It must contain `InvoiceNo`, `StockCode`,
   `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, and `Country`.
3. Create a fresh database, then run:

   ```powershell
   py manage.py makemigrations
   py manage.py migrate
   py manage.py createsuperuser
   ```

   `makemigrations` should only create migrations if you changed model definitions. The DS module currently has no
   database models of its own, so this patch does not require a DS migration.
4. Log in, open Data Science, inspect Wrangling and EDA, then open Preprocessing.
5. Use the existing ML dataset upload workflow to import the same raw CSV into the ML `Customer` table. That upload
   currently replaces existing `Customer` rows, which is appropriate only for your intentionally fresh database.
6. Run PCA/LDA from Machine Learning after the customer import and after the notebook model files (`scaler.pkl`,
   `pca_model.pkl`, `lda_model.pkl`) are present in the project `models/` directory. The existing ML PCA/LDA route
   requires those files; it does not train them itself.

## Routes

- `/ds/`
- `/ds/wrangling/`
- `/ds/eda/`
- `/ds/preprocessing/`
- `/ds/classification/`
- `/ds/regression/`
- `/ml/run-pca-lda/`
- `/ml/pca-lda/`

## Validation

This is a targeted template and navigation patch based on the latest pushed repository. Run `py manage.py check` and
open each route locally after copying it. Then run a classification and regression POST evaluation against your new CSV.
A successful `runserver` startup alone does not verify that the dataset schema or saved PCA/LDA model artifacts are
present.
