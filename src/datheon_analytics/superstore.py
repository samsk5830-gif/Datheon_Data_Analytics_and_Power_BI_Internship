"""Reusable cleaning and summary functions for Superstore sales data."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .exceptions import DataValidationError

REQUIRED_COLUMNS = (
    "Order Date",
    "Order ID",
    "Customer ID",
    "Category",
    "Region",
    "Product Name",
    "Sales",
    "Profit",
    "Quantity",
)
NUMERIC_COLUMNS = ("Sales", "Profit", "Quantity")
OPTIONAL_NUMERIC_COLUMNS = ("Discount",)


def _validate_frame(data: pd.DataFrame, required: tuple[str, ...]) -> None:
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")
    if data.empty:
        raise DataValidationError("The input dataset is empty.")

    missing = [column for column in required if column not in data.columns]
    if missing:
        raise DataValidationError(
            "Superstore dataset is missing required columns: "
            + ", ".join(missing)
        )


def _strip_text_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace in text fields without altering numeric or date columns."""
    for column in frame.columns:
        if frame[column].dtype == object or pd.api.types.is_string_dtype(
            frame[column].dtype
        ):
            frame[column] = frame[column].map(
                lambda value: value.strip() if isinstance(value, str) else value
            )
    return frame


def _safe_percentage(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return round((numerator / denominator) * 100, 2)


def _add_profit_margin(table: pd.DataFrame) -> pd.DataFrame:
    if table.empty:
        table["profit_margin_pct"] = pd.Series(dtype="float64")
        return table

    denominator = table["sales"].where(table["sales"].ne(0))
    table["profit_margin_pct"] = (table["profit"].div(denominator) * 100).round(2)
    return table


def _aggregate_by(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    table = (
        frame.groupby(column, dropna=False)
        .agg(
            orders=("Order ID", "nunique"),
            customers=("Customer ID", "nunique"),
            quantity=("Quantity", "sum"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
        )
        .reset_index()
    )
    return _add_profit_margin(table)


def prepare_superstore(data: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Validate and prepare Superstore rows for analysis.

    Rows with an invalid or missing order date are excluded because they cannot
    be assigned to a time period. Invalid or missing sales, profit, and quantity
    values are rejected rather than silently converted to zero. Exact duplicate
    rows are reported but are not removed automatically.

    Returns:
        A tuple containing the prepared DataFrame and a small data-quality report.
    """
    _validate_frame(data, REQUIRED_COLUMNS)
    rows_received = int(len(data))
    duplicate_rows = int(data.duplicated().sum())
    frame = _strip_text_columns(data.copy())

    parsed_dates = pd.to_datetime(frame["Order Date"], errors="coerce")
    invalid_order_dates = int(parsed_dates.isna().sum())
    frame["Order Date"] = parsed_dates
    frame = frame.loc[frame["Order Date"].notna()].copy()
    if frame.empty:
        raise DataValidationError(
            "No rows have a valid Order Date; nothing can be analyzed."
        )

    for column in ("Order ID", "Customer ID"):
        values = frame[column].astype("string").str.strip()
        invalid_identifiers = values.isna() | values.eq("")
        if bool(invalid_identifiers.any()):
            raise DataValidationError(
                f"{column} contains {int(invalid_identifiers.sum())} missing or blank values."
            )
        frame[column] = values

    for column in ("Category", "Region", "Product Name"):
        values = frame[column].astype("string").str.strip()
        frame[column] = values.mask(values.isna() | values.eq(""), "(Unknown)")

    numeric_columns = list(NUMERIC_COLUMNS)
    numeric_columns.extend(
        column for column in OPTIONAL_NUMERIC_COLUMNS if column in frame.columns
    )
    for column in numeric_columns:
        raw_values = frame[column].replace(r"^\s*$", pd.NA, regex=True)
        numeric_values = pd.to_numeric(raw_values, errors="coerce")
        invalid_format = raw_values.notna() & numeric_values.isna()
        if bool(invalid_format.any()):
            raise DataValidationError(
                f"{column} contains {int(invalid_format.sum())} non-numeric value(s)."
            )
        if column in NUMERIC_COLUMNS and bool(numeric_values.isna().any()):
            raise DataValidationError(
                f"{column} contains {int(numeric_values.isna().sum())} missing value(s); "
                "correct or remove those rows before analysis."
            )
        frame[column] = numeric_values

    frame["YearMonth"] = frame["Order Date"].dt.strftime("%Y-%m")
    quality = {
        "rows_received": rows_received,
        "rows_analyzed": int(len(frame)),
        "invalid_order_date_rows_excluded": invalid_order_dates,
        "duplicate_rows_detected_not_removed": duplicate_rows,
    }
    return frame, quality


def analyze_superstore(data: pd.DataFrame) -> dict[str, Any]:
    """Create core KPIs and aggregate tables for a Superstore sales dataset.

    The output contains only summary tables; it does not export customer-level
    rows. ``Discount`` analysis is included when that optional column exists.
    """
    frame, quality = prepare_superstore(data)

    total_sales = float(frame["Sales"].sum())
    total_profit = float(frame["Profit"].sum())
    order_count = int(frame["Order ID"].nunique())
    customer_count = int(frame["Customer ID"].nunique())
    quantity = float(frame["Quantity"].sum())

    kpis = {
        "records_analyzed": int(len(frame)),
        "orders": order_count,
        "customers": customer_count,
        "total_quantity": round(quantity, 2),
        "total_sales": round(total_sales, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": _safe_percentage(total_profit, total_sales),
        "average_order_value": (
            round(total_sales / order_count, 2) if order_count else None
        ),
    }

    monthly = _aggregate_by(frame, "YearMonth").rename(
        columns={"YearMonth": "year_month"}
    )
    monthly = monthly.sort_values("year_month", kind="stable").reset_index(drop=True)

    by_category = _aggregate_by(frame, "Category").sort_values(
        "sales", ascending=False, kind="stable"
    ).reset_index(drop=True)
    by_region = _aggregate_by(frame, "Region").sort_values(
        "sales", ascending=False, kind="stable"
    ).reset_index(drop=True)
    products = _aggregate_by(frame, "Product Name").sort_values(
        "sales", ascending=False, kind="stable"
    ).reset_index(drop=True)
    loss_making_products = products.loc[products["profit"] < 0].sort_values(
        "profit", kind="stable"
    ).reset_index(drop=True)

    if "Discount" in frame.columns:
        discount_analysis = _aggregate_by(frame, "Discount").sort_values(
            "Discount", kind="stable", na_position="last"
        ).reset_index(drop=True)
    else:
        discount_analysis = pd.DataFrame(
            columns=[
                "Discount",
                "orders",
                "customers",
                "quantity",
                "sales",
                "profit",
                "profit_margin_pct",
            ]
        )

    kpis["loss_making_products"] = int(len(loss_making_products))
    return {
        "kpis": kpis,
        "data_quality": quality,
        "monthly": monthly,
        "by_category": by_category,
        "by_region": by_region,
        "top_products": products,
        "loss_making_products": loss_making_products,
        "discount_analysis": discount_analysis,
    }
