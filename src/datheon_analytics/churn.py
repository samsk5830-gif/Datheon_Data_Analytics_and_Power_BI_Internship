"""Reusable cleaning and descriptive analysis for customer churn data."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .exceptions import DataValidationError

REQUIRED_COLUMNS = ("Churn",)
NUMERIC_COLUMNS = ("tenure", "MonthlyCharges", "TotalCharges")
SEGMENT_COLUMNS = (
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "TenureGroup",
)
HIGH_RISK_PROFILE = {
    "Contract": "Month-to-month",
    "InternetService": "Fiber optic",
    "PaymentMethod": "Electronic check",
    "OnlineSecurity": "No",
    "TechSupport": "No",
}


def _clean_text_column(series: pd.Series) -> pd.Series:
    values = series.astype("string").str.strip()
    return values.mask(values.eq(""), pd.NA)


def prepare_churn(data: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Normalize and validate a Telco-style churn dataset.

    ``Churn`` must contain only Yes/No values. Blank ``TotalCharges`` values
    are filled with zero only when ``tenure`` is zero, which represents a new
    customer with no accumulated charges. Other missing numeric values are
    retained and are not silently imputed.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    if data.empty:
        raise DataValidationError("The input dataset is empty.")

    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise DataValidationError(
            "Churn dataset is missing required columns: " + ", ".join(missing)
        )

    frame = data.copy()
    duplicate_rows = int(frame.duplicated().sum())
    rows_received = int(len(frame))

    for column in frame.columns:
        if frame[column].dtype == object or pd.api.types.is_string_dtype(
            frame[column].dtype
        ):
            frame[column] = _clean_text_column(frame[column])

    for column in NUMERIC_COLUMNS:
        if column not in frame.columns:
            continue
        raw_values = frame[column].replace(r"^\s*$", pd.NA, regex=True)
        numeric_values = pd.to_numeric(raw_values, errors="coerce")
        invalid_format = raw_values.notna() & numeric_values.isna()
        if bool(invalid_format.any()):
            raise DataValidationError(
                f"{column} contains {int(invalid_format.sum())} non-numeric value(s)."
            )
        frame[column] = numeric_values

    if "tenure" in frame.columns and bool((frame["tenure"].dropna() < 0).any()):
        raise DataValidationError("tenure cannot contain negative values.")

    zero_filled_total_charges = 0
    if "TotalCharges" in frame.columns and "tenure" in frame.columns:
        zero_tenure_blank_charges = (
            frame["TotalCharges"].isna() & frame["tenure"].eq(0)
        )
        zero_filled_total_charges = int(zero_tenure_blank_charges.sum())
        frame.loc[zero_tenure_blank_charges, "TotalCharges"] = 0.0

    target_text = frame["Churn"].astype("string").str.strip()
    normalized_target = target_text.str.casefold().map({"yes": "Yes", "no": "No"})
    invalid_target = normalized_target.isna()
    if bool(invalid_target.any()):
        invalid_count = int(invalid_target.sum())
        raise DataValidationError(
            f"Churn contains {invalid_count} missing or unsupported value(s); "
            "expected Yes or No."
        )
    frame["Churn"] = normalized_target

    if "customerID" in frame.columns:
        customer_ids = _clean_text_column(frame["customerID"])
        missing_customer_ids = customer_ids.isna()
        if bool(missing_customer_ids.any()):
            raise DataValidationError(
                f"customerID contains {int(missing_customer_ids.sum())} missing value(s)."
            )
        duplicate_customer_ids = int(customer_ids.duplicated().sum())
        if duplicate_customer_ids:
            raise DataValidationError(
                "customerID must be unique for this customer-level analysis; found "
                f"{duplicate_customer_ids} duplicate ID(s)."
            )
        frame["customerID"] = customer_ids

    if "tenure" in frame.columns:
        frame["TenureGroup"] = pd.cut(
            frame["tenure"],
            bins=[-1, 12, 24, 48, float("inf")],
            labels=["0-12 months", "13-24 months", "25-48 months", "49+ months"],
            include_lowest=True,
        )

    quality = {
        "rows_received": rows_received,
        "rows_analyzed": int(len(frame)),
        "duplicate_rows_detected_not_removed": duplicate_rows,
        "zero_tenure_total_charges_filled": zero_filled_total_charges,
    }
    return frame, quality


def _segment_churn_rates(frame: pd.DataFrame, dimensions: list[str]) -> pd.DataFrame:
    columns = [
        "dimension",
        "segment",
        "customers",
        "churned_customers",
        "retained_customers",
        "churn_rate_pct",
        "retention_rate_pct",
    ]
    tables: list[pd.DataFrame] = []

    for dimension in dimensions:
        segment_values = frame[dimension].astype("string").fillna("(Missing)")
        grouped = (
            pd.DataFrame(
                {
                    "segment": segment_values,
                    "_churned": frame["Churn"].eq("Yes").astype("int64"),
                }
            )
            .groupby("segment", dropna=False)["_churned"]
            .agg(customers="size", churned_customers="sum")
            .reset_index()
        )
        grouped["retained_customers"] = (
            grouped["customers"] - grouped["churned_customers"]
        )
        grouped["churn_rate_pct"] = (
            grouped["churned_customers"].div(grouped["customers"]) * 100
        ).round(2)
        grouped["retention_rate_pct"] = (
            grouped["retained_customers"].div(grouped["customers"]) * 100
        ).round(2)
        grouped.insert(0, "dimension", dimension)
        tables.append(grouped[columns])

    if not tables:
        return pd.DataFrame(columns=columns)
    return pd.concat(tables, ignore_index=True)


def _high_risk_summary(frame: pd.DataFrame) -> dict[str, Any]:
    missing_columns = [
        column for column in HIGH_RISK_PROFILE if column not in frame.columns
    ]
    if missing_columns:
        return {
            "available": False,
            "missing_columns": missing_columns,
            "filters": HIGH_RISK_PROFILE.copy(),
        }

    matches = pd.Series(True, index=frame.index, dtype="bool")
    for column, expected in HIGH_RISK_PROFILE.items():
        values = frame[column].astype("string").str.strip().str.casefold()
        matches &= values.eq(expected.casefold()).fillna(False)

    segment = frame.loc[matches]
    customers = int(len(segment))
    churned = int(segment["Churn"].eq("Yes").sum())
    retained = customers - churned
    return {
        "available": True,
        "filters": HIGH_RISK_PROFILE.copy(),
        "customers": customers,
        "churned_customers": churned,
        "retained_customers": retained,
        "churn_rate_pct": round((churned / customers) * 100, 2) if customers else None,
    }


def analyze_churn(data: pd.DataFrame) -> dict[str, Any]:
    """Summarize churn, segment rates, and a rule-based high-risk cohort.

    The high-risk cohort is a descriptive segment defined by the filters used
    in the original analysis. Its churn rate is calculated from the input rows
    on every run; no customer-level records or predictive scores are returned.
    """
    frame, quality = prepare_churn(data)
    total_customers = int(len(frame))
    churned_customers = int(frame["Churn"].eq("Yes").sum())
    retained_customers = total_customers - churned_customers

    dimensions = [column for column in SEGMENT_COLUMNS if column in frame.columns]
    segment_rates = _segment_churn_rates(frame, dimensions)
    high_risk_profile = _high_risk_summary(frame)

    summary: dict[str, Any] = {
        "total_customers": total_customers,
        "churned_customers": churned_customers,
        "retained_customers": retained_customers,
        "churn_rate_pct": round((churned_customers / total_customers) * 100, 2),
        "retention_rate_pct": round((retained_customers / total_customers) * 100, 2),
    }
    if "customerID" in frame.columns:
        summary["unique_customer_ids"] = int(frame["customerID"].nunique())

    return {
        "summary": summary,
        "data_quality": quality,
        "segment_rates": segment_rates,
        "high_risk_profile": high_risk_profile,
    }
