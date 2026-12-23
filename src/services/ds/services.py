"""Data Science services for AI-MARKX.

This module reads the repository's Online Retail dataset and reuses the
existing ML customer-feature engineering implementation. It does not modify
or delete the existing Customer, ModelArtifact, or MLPrediction records.
"""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


REQUIRED_COLUMNS = [
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country",
]
CLASSIFICATION_FEATURES = [
    "recency", "frequency", "product_diversity", "homeware_pct",
    "stationery_pct", "gadgets_pct", "decorations_pct",
    "kitchenware_pct", "other_pct",
]
REGRESSION_FEATURES = ["recency", "frequency", "product_diversity"]


def get_dataset_path():
    """Find the original transaction dataset, with a cleaned-data fallback."""
    candidates = [
        Path(settings.BASE_DIR) / "data" / "OnlineRetail.csv",
        Path(settings.BASE_DIR) / "data" / "cleaned_data.csv",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "Dataset not found. Expected data/OnlineRetail.csv in the project root."
    )


@lru_cache(maxsize=2)
def _read_csv_cached(path_string, modified_time):
    # The mtime cache automatically refreshes if the dataset file changes.
    return pd.read_csv(path_string, encoding="ISO-8859-1", low_memory=False)


def load_raw_dataset():
    path = get_dataset_path()
    return _read_csv_cached(str(path), path.stat().st_mtime).copy(deep=True)


def _validate_columns(df):
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(
            "The selected dataset does not have the Online Retail columns: "
            + ", ".join(missing)
        )


def clean_transactions(raw_df=None):
    """Apply transparent, sequential transaction-cleaning steps."""
    df = raw_df.copy() if raw_df is not None else load_raw_dataset()
    _validate_columns(df)
    counts = {"original": len(df)}

    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df = df.drop_duplicates().copy()
    counts["after_duplicates"] = len(df)

    df = df.dropna(subset=["CustomerID"]).copy()
    counts["after_missing_customer"] = len(df)

    df = df[~df["InvoiceNo"].str.upper().str.startswith("C")].copy()
    counts["after_cancellations"] = len(df)

    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df = df[
        df["Quantity"].gt(0)
        & df["UnitPrice"].gt(0)
        & df["Quantity"].notna()
        & df["UnitPrice"].notna()
    ].copy()
    counts["after_invalid_values"] = len(df)

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df = df.dropna(subset=["InvoiceDate"]).copy()
    counts["after_invalid_dates"] = len(df)

    df["TotalPrice"] = df["Quantity"] * df["UnitPrice"]
    counts["final"] = len(df)
    return df, counts


def get_wrangling_report():
    raw = load_raw_dataset()
    clean, counts = clean_transactions(raw)
    missing = [
        {"column": str(column), "count": int(value),
         "percentage": round(float(value) / max(len(raw), 1) * 100, 2)}
        for column, value in raw.isna().sum().items()
    ]
    missing.sort(key=lambda item: item["count"], reverse=True)
    steps = [
        {"name": "Original transaction records", "remaining": counts["original"], "removed": 0},
        {"name": "Remove exact duplicate rows", "remaining": counts["after_duplicates"], "removed": counts["original"] - counts["after_duplicates"]},
        {"name": "Remove rows without CustomerID", "remaining": counts["after_missing_customer"], "removed": counts["after_duplicates"] - counts["after_missing_customer"]},
        {"name": "Remove cancelled invoices", "remaining": counts["after_cancellations"], "removed": counts["after_missing_customer"] - counts["after_cancellations"]},
        {"name": "Remove invalid quantity or price", "remaining": counts["after_invalid_values"], "removed": counts["after_cancellations"] - counts["after_invalid_values"]},
        {"name": "Remove invalid invoice dates", "remaining": counts["final"], "removed": counts["after_invalid_values"] - counts["final"]},
    ]
    preview = clean.head(10).replace({np.nan: None}).values.tolist()
    return {
        "dataset_name": get_dataset_path().name,
        "original_rows": counts["original"],
        "clean_rows": counts["final"],
        "removed_rows": counts["original"] - counts["final"],
        "duplicate_rows": counts["original"] - counts["after_duplicates"],
        "missing_customer_rows": counts["after_duplicates"] - counts["after_missing_customer"],
        "cancelled_rows": counts["after_missing_customer"] - counts["after_cancellations"],
        "invalid_value_rows": counts["after_cancellations"] - counts["after_invalid_values"],
        "invalid_date_rows": counts["after_invalid_values"] - counts["final"],
        "missing_values": missing,
        "steps": steps,
        "preview": preview,
        "columns": list(clean.columns),
    }


def build_customer_features(clean_df=None):
    """Reuse the existing ML feature-engineering code, with normalized names."""
    from src.services.ml.notebook_utils import create_customer_features

    if clean_df is None:
        clean_df, _ = clean_transactions()
    customer_df = create_customer_features(clean_df)
    rename = {
        "Recency": "recency",
        "Frequency": "frequency",
        "Monetary": "monetary",
        "Product_Diversity": "product_diversity",
        "Avg_Spend": "avg_spend",
        "Homeware_Percent": "homeware_pct",
        "Stationery_Percent": "stationery_pct",
        "Gadgets_Percent": "gadgets_pct",
        "Decorations_Percent": "decorations_pct",
        "Kitchenware_Percent": "kitchenware_pct",
        "Other_Percent": "other_pct",
    }
    customer_df = customer_df.rename(columns=rename)
    if "customer_id" not in customer_df.columns and "CustomerID" in customer_df.columns:
        customer_df["customer_id"] = customer_df["CustomerID"].astype(str)
    for column in CLASSIFICATION_FEATURES + ["monetary"]:
        if column not in customer_df.columns:
            customer_df[column] = 0
        customer_df[column] = pd.to_numeric(customer_df[column], errors="coerce")
    customer_df = customer_df.replace([np.inf, -np.inf], np.nan)
    customer_df = customer_df.dropna(subset=["monetary"])
    return customer_df


def get_eda_report():
    clean, _ = clean_transactions()
    customers = build_customer_features(clean)

    numeric = clean[["Quantity", "UnitPrice", "TotalPrice"]].describe().round(2)
    descriptive_stats = []
    for stat_name, row in numeric.iterrows():
        descriptive_stats.append({"stat": str(stat_name), **{k: float(v) for k, v in row.items()}})

    country_counts = clean["Country"].fillna("Unknown").value_counts().head(10)
    top_countries = [{"name": str(k), "count": int(v)} for k, v in country_counts.items()]

    product_counts = clean.groupby("Description", dropna=True)["Quantity"].sum().sort_values(ascending=False).head(10)
    top_products = [{"name": str(k)[:70], "quantity": int(v)} for k, v in product_counts.items()]

    category_columns = ["homeware_pct", "stationery_pct", "gadgets_pct", "decorations_pct", "kitchenware_pct", "other_pct"]
    category_labels = ["Homeware", "Stationery", "Gadgets", "Decorations", "Kitchenware", "Other"]
    category_values = [round(float(customers[column].fillna(0).mean()), 2) for column in category_columns]
    country_labels = [item["name"] for item in top_countries]
    country_values = [item["count"] for item in top_countries]

    corr_features = ["recency", "frequency", "monetary", "product_diversity", "avg_spend"]
    corr = customers[corr_features].corr(numeric_only=True).round(2).fillna(0)
    correlation = [
        {"feature": str(index), "values": [float(v) for v in corr.loc[index].tolist()]}
        for index in corr.index
    ]
    return {
        "transaction_count": len(clean),
        "customer_count": len(customers),
        "total_revenue": round(float(clean["TotalPrice"].sum()), 2),
        "average_order_line": round(float(clean["TotalPrice"].mean()), 2),
        "descriptive_stats": descriptive_stats,
        "top_countries": top_countries,
        "top_products": top_products,
        "country_labels_json": json.dumps(country_labels),
        "country_values_json": json.dumps(country_values),
        "category_labels_json": json.dumps(category_labels),
        "category_values_json": json.dumps(category_values),
        "correlation_features": corr_features,
        "correlation": correlation,
    }


def get_preprocessing_report():
    clean, counts = clean_transactions()
    customers = build_customer_features(clean)
    features = customers[CLASSIFICATION_FEATURES].replace([np.inf, -np.inf], np.nan)
    missing_features = [
        {"feature": column, "missing": int(features[column].isna().sum())}
        for column in features.columns
    ]
    sample = customers[["customer_id", "recency", "frequency", "monetary", "product_diversity"]].head(10)
    sample = sample.replace({np.nan: None}).to_dict("records")
    train_count = int(len(customers) * 0.8)
    return {
        "raw_rows": counts["original"],
        "clean_rows": counts["final"],
        "customer_rows": len(customers),
        "feature_count": len(CLASSIFICATION_FEATURES),
        "features": CLASSIFICATION_FEATURES,
        "missing_features": missing_features,
        "train_count": train_count,
        "test_count": len(customers) - train_count,
        "sample": sample,
    }


def _split_data(df, target, feature_columns):
    X = df[feature_columns].replace([np.inf, -np.inf], np.nan)
    y = target.astype(int)
    stratify = y if y.value_counts().min() >= 2 else None
    return train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=stratify
    )


def evaluate_classification(model_name="logistic"):
    customers = build_customer_features()
    if len(customers) < 10:
        raise ValueError("At least 10 customer records are required for classification evaluation.")

    threshold = float(customers["monetary"].quantile(0.80))
    y = (customers["monetary"] >= threshold).astype(int)
    if y.nunique() < 2:
        raise ValueError("The customer data does not contain both target classes.")
    X_train, X_test, y_train, y_test = _split_data(customers, y, CLASSIFICATION_FEATURES)

    if model_name == "random_forest":
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestClassifier(
                n_estimators=200, random_state=42,
                class_weight="balanced_subsample", n_jobs=-1,
            )),
        ])
        display_name = "Random Forest Classifier"
    else:
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                max_iter=1000, random_state=42, class_weight="balanced"
            )),
        ])
        display_name = "Logistic Regression"

    estimator.fit(X_train, y_train)
    predictions = estimator.predict(X_test)
    matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
    tn, fp, fn, tp = [int(v) for v in matrix.ravel()]
    probabilities = estimator.predict_proba(X_test)[:, 1] if hasattr(estimator, "predict_proba") else None
    report = classification_report(
        y_test, predictions, labels=[0, 1], target_names=["Standard", "High Value"],
        output_dict=True, zero_division=0,
    )
    return {
        "model_name": display_name,
        "model_key": model_name,
        "threshold": round(threshold, 2),
        "train_count": len(X_train),
        "test_count": len(X_test),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
        "specificity": round(float(tn / (tn + fp)), 4) if (tn + fp) else 0,
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4) if probabilities is not None and y_test.nunique() == 2 else None,
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "matrix": [[tn, fp], [fn, tp]],
        "class_report": [
            {"label": label, "precision": round(float(report[label]["precision"]), 4),
             "recall": round(float(report[label]["recall"]), 4),
             "f1": round(float(report[label]["f1-score"]), 4),
             "support": int(report[label]["support"])}
            for label in ["Standard", "High Value"]
        ],
        "features": CLASSIFICATION_FEATURES,
    }


def evaluate_regression(model_name="linear"):
    customers = build_customer_features()
    if len(customers) < 10:
        raise ValueError("At least 10 customer records are required for regression evaluation.")

    # Monetary is the target. avg_spend is deliberately excluded because it is
    # calculated from monetary and frequency and would leak target information.
    X_train, X_test, y_train, y_test = train_test_split(
        customers[REGRESSION_FEATURES].replace([np.inf, -np.inf], np.nan),
        customers["monetary"], test_size=0.2, random_state=42,
    )

    if model_name == "random_forest":
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestRegressor(
                n_estimators=200, random_state=42, n_jobs=-1,
                min_samples_leaf=2,
            )),
        ])
        display_name = "Random Forest Regressor"
    else:
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ])
        display_name = "Linear Regression"

    estimator.fit(X_train, y_train)
    predictions = estimator.predict(X_test)
    mse = float(mean_squared_error(y_test, predictions))
    r2 = float(r2_score(y_test, predictions)) if len(y_test) > 1 else 0.0
    preview = [
        {"actual": round(float(actual), 2), "predicted": round(float(predicted), 2),
         "error": round(float(actual - predicted), 2)}
        for actual, predicted in list(zip(y_test.iloc[:10], predictions[:10]))
    ]
    return {
        "model_name": display_name,
        "model_key": model_name,
        "train_count": len(X_train),
        "test_count": len(X_test),
        "mae": round(float(mean_absolute_error(y_test, predictions)), 2),
        "mse": round(mse, 2),
        "rmse": round(float(np.sqrt(mse)), 2),
        "r2": round(r2, 4),
        "preview": preview,
        "features": REGRESSION_FEATURES,
        "target": "monetary",
    }


def get_dashboard_overview():
    report = get_wrangling_report()
    clean, _ = clean_transactions()
    customers = build_customer_features(clean)
    return {
        "dataset_name": report["dataset_name"],
        "raw_rows": report["original_rows"],
        "clean_rows": report["clean_rows"],
        "removed_rows": report["removed_rows"],
        "customer_count": len(customers),
        "column_count": len(load_raw_dataset().columns),
        "missing_cells": sum(item["count"] for item in report["missing_values"]),
    }
