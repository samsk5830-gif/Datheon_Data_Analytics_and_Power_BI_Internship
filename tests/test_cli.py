import json

import pandas as pd

from datheon_analytics.cli import main


def test_churn_cli_writes_aggregate_outputs(tmp_path) -> None:
    source = tmp_path / "churn.csv"
    output_dir = tmp_path / "results"
    pd.DataFrame(
        {
            "customerID": ["C-1", "C-2"],
            "Churn": ["Yes", "No"],
            "Contract": ["Month-to-month", "One year"],
            "InternetService": ["Fiber optic", "DSL"],
            "PaymentMethod": ["Electronic check", "Mailed check"],
            "OnlineSecurity": ["No", "Yes"],
            "TechSupport": ["No", "Yes"],
        }
    ).to_csv(source, index=False)

    exit_code = main(["churn", str(source), "--output-dir", str(output_dir)])

    assert exit_code == 0
    assert (output_dir / "churn_summary.json").is_file()
    assert (output_dir / "churn_rates_by_segment.csv").is_file()
    summary = json.loads((output_dir / "churn_summary.json").read_text())
    assert summary["summary"]["churn_rate_pct"] == 50.0
    assert summary["high_risk_profile"]["churn_rate_pct"] == 100.0
    assert "C-1" not in (output_dir / "churn_summary.json").read_text()
    assert "C-1" not in (output_dir / "churn_rates_by_segment.csv").read_text()


def test_superstore_cli_writes_kpis_and_tables(tmp_path) -> None:
    source = tmp_path / "superstore.csv"
    output_dir = tmp_path / "results"
    pd.DataFrame(
        {
            "Order Date": ["01/01/2024", "02/01/2024"],
            "Order ID": ["O-1", "O-2"],
            "Customer ID": ["C-1", "C-2"],
            "Category": ["Technology", "Furniture"],
            "Region": ["West", "East"],
            "Product Name": ["Widget", "Desk"],
            "Sales": [100.0, 50.0],
            "Profit": [20.0, -5.0],
            "Quantity": [2, 1],
        }
    ).to_csv(source, index=False)

    exit_code = main(["superstore", str(source), "--output-dir", str(output_dir)])

    assert exit_code == 0
    assert (output_dir / "superstore_summary.json").is_file()
    assert (output_dir / "sales_by_month.csv").is_file()
    summary = json.loads(
        (output_dir / "superstore_summary.json").read_text()
    )
    assert summary["kpis"]["total_sales"] == 150.0
