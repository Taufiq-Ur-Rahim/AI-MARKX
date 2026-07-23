"""Utility functions from notebooks for data processing"""
import pandas as pd
import numpy as np
import json
import os
from django.conf import settings

# Category keywords from notebook
CATEGORY_KEYWORDS = {
    "Homeware": ["HOME", "MUG", "CANDLE", "LANTERN", "CUSHION"],
    "Stationery": ["CARD", "NOTEBOOK", "PEN", "PAPER", "ENVELOPE"],
    "Gadgets": ["LIGHT", "CLOCK", "BATTERY", "ALARM"],
    "Decorations": ["CHRISTMAS", "DECORATION", "BUNTING", "GARLAND"],
    "Kitchenware": ["BAKING", "CAKE", "TIN", "JAR", "BOWL"]
}


def load_and_clean(file_path):
    """Load and clean dataset (from notebook 01)"""
    df = pd.read_csv(file_path, encoding='ISO-8859-1')

    # Remove null CustomerID
    df = df.dropna(subset=["CustomerID"])

    # Remove cancelled orders
    df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]

    # Remove invalid Quantity and UnitPrice
    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]

    # Convert InvoiceDate to datetime
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Create TotalPrice
    df["TotalPrice"] = df["Quantity"] * df["UnitPrice"]

    return df


def assign_category(description):
    """Assign category based on keywords (from notebook 01)"""
    if pd.isna(description):
        return "Other"

    description = str(description).upper()

    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in description:
                return category

    return "Other"


def create_customer_features(df):
    """Create customer-level features (from notebook 01)"""
    snapshot_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    # Assign categories
    df["Category"] = df["Description"].apply(assign_category)

    # Recency
    recency = df.groupby("CustomerID")["InvoiceDate"].max().reset_index()
    recency["Recency"] = (snapshot_date - recency["InvoiceDate"]).dt.days

    # Frequency
    frequency = df.groupby("CustomerID")["InvoiceNo"].nunique().reset_index()
    frequency.columns = ["CustomerID", "Frequency"]

    # Monetary
    monetary = df.groupby("CustomerID")["TotalPrice"].sum().reset_index()
    monetary.columns = ["CustomerID", "Monetary"]

    # Product Diversity
    diversity = df.groupby("CustomerID")["StockCode"].nunique().reset_index()
    diversity.columns = ["CustomerID", "Product_Diversity"]

    # Merge
    customer_df = recency.merge(frequency, on="CustomerID")
    customer_df = customer_df.merge(monetary, on="CustomerID")
    customer_df = customer_df.merge(diversity, on="CustomerID")

    # Avg Spend
    customer_df["Avg_Spend"] = customer_df["Monetary"] / customer_df["Frequency"]

    # Category spend percentages
    category_spend = pd.pivot_table(
        df,
        index="CustomerID",
        columns="Category",
        values="TotalPrice",
        aggfunc="sum",
        fill_value=0
    ).reset_index()

    customer_df = customer_df.merge(category_spend, on="CustomerID", how="left")
    customer_df.fillna(0, inplace=True)

    categories = ["Homeware", "Stationery", "Gadgets", "Decorations", "Kitchenware", "Other"]
    for category in categories:
        if category in customer_df.columns:
            col_name = category.lower() + "_pct"
            customer_df[col_name] = (customer_df[category] / customer_df["Monetary"]) * 100
            customer_df[col_name] = customer_df[col_name].fillna(0)

    # Rename columns to match Django model
    customer_df = customer_df.rename(columns={
        'Recency': 'recency',
        'Frequency': 'frequency',
        'Monetary': 'monetary',
        'Product_Diversity': 'product_diversity',
        'Avg_Spend': 'avg_spend',
    })

    # Convert customer_id to int
    customer_df['customer_id'] = customer_df['CustomerID'].astype(int)

    return customer_df