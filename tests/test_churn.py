import pandas as pd
import pytest

from datheon_analytics.churn import analyze_churn
from datheon_analytics.exceptions import DataValidationError


@pytest.fixture
def churn_data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "customerID": ["A-1", "A-2", "A-3", "A-4"],
            "Churn": ["Yes", "No", "Yes", "No"],
            "Contract": ["Month-to-month", "Month-to-month", "One year", "Two year"],
            "InternetService": ["Fiber optic", "Fiber optic", "DSL", "No"],
            "PaymentMethod": [
                "Electronic check",
                "Electronic check",
                "Mailed check",
                "Bank transfer",
            ],
            "OnlineSecurity": ["No", "No", "Yes", "Yes"],
            "TechSupport": ["No", "No", "Yes", "No"],
            "tenure": [0, 6, 24, 72],
            "MonthlyCharges": [70.0, 80.0, 55.0, 20.0],
            "TotalCharges": [" ", "480", "1320", "1440"],
        }
    )


def test_churn_summary_and_risk_rate_are_computed_from_data(
    churn_data: pd.DataFrame,
) -> None:
    result = analyze_churn(churn_data)

    assert result["summary"]["total_customers"] == 4
    assert result["summary"]["churned_customers"] == 2
    assert result["summary"]["retained_customers"] == 2
    assert result["summary"]["churn_rate_pct"] == pytest.approx(50.0)

    risk = result["high_risk_profile"]
    assert risk["available"] is True
    assert risk["customers"] == 2
    assert risk["churned_customers"] == 1
    assert risk["churn_rate_pct"] == pytest.approx(50.0)

    assert result["data_quality"]["zero_tenure_total_charges_filled"] == 1
    assert "TenureGroup" in result["segment_rates"]["dimension"].unique()


def test_segment_rates_include_denominators(churn_data: pd.DataFrame) -> None:
    result = analyze_churn(churn_data)
    contracts = result["segment_rates"].query("dimension == 'Contract'")
    month_to_month = contracts.loc[
        contracts["segment"] == "Month-to-month"
    ].iloc[0]

    assert month_to_month["customers"] == 2
    assert month_to_month["churned_customers"] == 1
    assert month_to_month["churn_rate_pct"] == pytest.approx(50.0)


def test_missing_risk_features_mark_the_cohort_unavailable() -> None:
    data = pd.DataFrame({"Churn": ["Yes", "No"], "Contract": ["Month-to-month"] * 2})

    result = analyze_churn(data)

    assert result["high_risk_profile"]["available"] is False
    assert "InternetService" in result["high_risk_profile"]["missing_columns"]


def test_unsupported_churn_values_are_rejected() -> None:
    data = pd.DataFrame({"Churn": ["Yes", "Maybe"]})

    with pytest.raises(DataValidationError, match="expected Yes or No"):
        analyze_churn(data)


def test_duplicate_customer_ids_are_rejected(churn_data: pd.DataFrame) -> None:
    churn_data.loc[1, "customerID"] = churn_data.loc[0, "customerID"]

    with pytest.raises(DataValidationError, match="customerID must be unique"):
        analyze_churn(churn_data)
