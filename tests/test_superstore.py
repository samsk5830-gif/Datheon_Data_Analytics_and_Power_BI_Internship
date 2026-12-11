import pandas as pd
import pytest

from datheon_analytics.exceptions import DataValidationError
from datheon_analytics.superstore import analyze_superstore


@pytest.fixture
def superstore_data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Order Date": ["01/15/2024", "01/20/2024", "02/01/2024"],
            "Order ID": ["O-1", "O-1", "O-2"],
            "Customer ID": ["C-1", "C-1", "C-2"],
            "Category": ["Technology", "Furniture", "Technology"],
            "Region": ["West", "East", "East"],
            "Product Name": ["Widget", "Desk", "Widget"],
            "Sales": [100.0, 50.0, 75.0],
            "Profit": [20.0, -5.0, 15.0],
            "Quantity": [2, 1, 3],
            "Discount": [0.1, 0.2, 0.05],
        }
    )


def test_superstore_kpis_and_aggregates(superstore_data: pd.DataFrame) -> None:
    result = analyze_superstore(superstore_data)

    assert result["kpis"]["records_analyzed"] == 3
    assert result["kpis"]["orders"] == 2
    assert result["kpis"]["customers"] == 2
    assert result["kpis"]["total_sales"] == pytest.approx(225.0)
    assert result["kpis"]["total_profit"] == pytest.approx(30.0)
    assert result["kpis"]["profit_margin_pct"] == pytest.approx(13.33)
    assert result["kpis"]["average_order_value"] == pytest.approx(112.5)
    assert result["kpis"]["loss_making_products"] == 1

    assert result["monthly"]["year_month"].tolist() == ["2024-01", "2024-02"]
    assert result["monthly"]["sales"].tolist() == [150.0, 75.0]
    assert result["loss_making_products"]["Product Name"].tolist() == ["Desk"]
    assert result["data_quality"]["rows_analyzed"] == 3


def test_invalid_order_date_is_excluded_and_reported(
    superstore_data: pd.DataFrame,
) -> None:
    invalid_row = superstore_data.iloc[[0]].copy()
    invalid_row["Order Date"] = "not-a-date"
    data = pd.concat([superstore_data, invalid_row], ignore_index=True)

    result = analyze_superstore(data)

    assert result["kpis"]["records_analyzed"] == 3
    assert result["data_quality"]["rows_received"] == 4
    assert result["data_quality"]["invalid_order_date_rows_excluded"] == 1


def test_missing_required_column_fails_with_a_clear_message(
    superstore_data: pd.DataFrame,
) -> None:
    with pytest.raises(DataValidationError, match="Category"):
        analyze_superstore(superstore_data.drop(columns=["Category"]))


def test_invalid_numeric_value_is_not_silently_coerced(
    superstore_data: pd.DataFrame,
) -> None:
    superstore_data["Sales"] = superstore_data["Sales"].astype(object)
    superstore_data.loc[0, "Sales"] = "not-a-number"

    with pytest.raises(DataValidationError, match="Sales"):
        analyze_superstore(superstore_data)
