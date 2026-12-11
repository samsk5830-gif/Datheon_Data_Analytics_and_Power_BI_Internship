# Datheon Data Analytics & Power BI Internship

A portfolio of four analytics deliverables combining Python-based exploratory analysis with interactive Power BI dashboards. The repository also includes a small, reusable Python toolkit for repeatable Superstore sales and customer churn summaries.

> **Data note:** Source CSV files are not included. Add datasets you are licensed to use under `data/raw/` or provide a local path to the command-line tools. No data is downloaded automatically.

## Contents

- [Project overview](#project-overview)
- [Repository layout](#repository-layout)
- [Reusable analytics toolkit](#reusable-analytics-toolkit)
- [Setup](#setup)
- [Run an analysis](#run-an-analysis)
- [Run the tests](#run-the-tests)
- [Working with the notebooks and Power BI files](#working-with-the-notebooks-and-power-bi-files)
- [Data quality, privacy, and interpretation](#data-quality-privacy-and-interpretation)
- [License](#license)

## Project overview

| Task | Focus | Main deliverables |
| --- | --- | --- |
| **1 — Superstore EDA** | Customer, product, regional, time-series, discount, and profitability analysis | `Task_1_Superstore_EDA.ipynb`, `Task_1_EDA_Report.pdf` |
| **2 — Superstore dashboard** | Four-page interactive sales and profitability dashboard | `Task_2_Dashboard.pbix`, `Task_2_Dashboard_Report.pdf` |
| **3 — Customer churn** | Customer churn, retention, tenure, contract, payment, and service analysis | `Task_3_churn_analysis.ipynb`, `Task_3_Dashboard.pbix`, `Task_3_Churn_Analysis_Report.pdf` |
| **4 — Financial performance** | Revenue, profit margin, product/segment comparisons, budget targets, and discount scenarios | `Task_4_Dashboard.pbix`, `Task_4_Financial_Analysis_Report.pdf` |

### Reported highlights

The figures below summarize the original reports and depend on the source data used for those deliverables.

- **Task 1 — Superstore EDA:** Technology led category sales, the West region led regional sales and profit, June was the strongest sales month, and a 50% discount level was associated with negative average profit.
- **Task 2 — Sales dashboard:** The West region led in sales and profit, Technology was the highest-profit category, 299 products were reported as loss-making, and higher discounts were associated with lower profitability.
- **Task 3 — Customer churn:** The report recorded a 26.54% overall churn rate. Customers in their first 12 months and electronic-check customers showed elevated churn; the rule-defined high-risk cohort recorded 65.82%. The notebook now calculates the cohort rate from current data rather than using fixed counts.
- **Task 4 — Financial performance:** The report recorded $127.93M gross sales, $118.73M net sales, $16.89M profit, and a 14.23% profit margin. Government generated approximately $11.39M in profit, and Paseo contributed 27.8% of product sales.

Power BI `.pbix` files are editable with Power BI Desktop. The reports are provided as convenient read-only summaries.

## Repository layout

```text
.
├── .github/workflows/ci.yml       # Automated test workflow
├── docs/DATA_GUIDE.md             # Expected CSV fields and cleaning rules
├── src/datheon_analytics/         # Reusable Python package and CLI
├── tests/                         # Unit and CLI tests
├── Task_1_Superstore_EDA.ipynb    # Superstore EDA notebook
├── Task_1_EDA_Report.pdf
├── Task_2_Dashboard.pbix
├── Task_2_Dashboard_Report.pdf
├── Task_3_churn_analysis.ipynb    # Churn analysis notebook
├── Task_3_Dashboard.pbix
├── Task_3_Churn_Analysis_Report.pdf
├── Task_4_Dashboard.pbix
├── Task_4_Financial_Analysis_Report.pdf
├── LICENSE
├── pyproject.toml
└── README.md
```

## Reusable analytics toolkit

The package under `src/datheon_analytics/` gives the two notebook analyses a local, repeatable command-line workflow:

- **Superstore:** validates the required fields, summarizes sales/profit/quantity, and exports monthly, category, regional, product, loss-making product, and (when available) discount tables.
- **Churn:** validates `Yes`/`No` labels, computes overall and segment churn/retention rates, and measures the predefined high-risk cohort from the loaded data.
- **Quality checks:** rejects invalid required numeric values, reports excluded invalid Superstore dates and duplicate source rows, and validates unique customer IDs for churn when that field is present.
- **Safer outputs:** writes aggregate churn results only; it does not export customer-level churn records.

The Task 2 and Task 4 dashboard files remain Power BI deliverables. Their original source datasets and transformation schemas are not included, so the Python toolkit does not invent or recreate those dashboard calculations.

## Setup

Requirements: Python 3.10 or newer.

```bash
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the package and test dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

To run or edit the Jupyter notebooks, install the optional notebook dependencies too:

```bash
python -m pip install -e ".[dev,notebooks]"
```

## Run an analysis

Put your licensed source CSVs in `data/raw/` (that folder is git-ignored), or supply another local path.

```bash
# Superstore sales
datheon-analytics superstore data/raw/superstore_sales.csv \
  --output-dir outputs/superstore

# Telco customer churn
datheon-analytics churn data/raw/telco_customer_churn.csv \
  --output-dir outputs/churn
```

The same commands are available without installing the console entry point:

```bash
python -m datheon_analytics superstore path/to/superstore_sales.csv
python -m datheon_analytics churn path/to/telco_customer_churn.csv
```

Results are written to `outputs/` by default. Superstore outputs include KPI JSON and CSV summaries by month, category, region, product, and discount. Churn outputs include KPI/quality/risk-profile JSON and an aggregate churn-rate-by-segment CSV. The CLI prints a concise completion message; raw rows are not copied into the output folder.

See [`docs/DATA_GUIDE.md`](docs/DATA_GUIDE.md) for required columns, supported fields, and cleaning behavior.

## Run the tests

```bash
python -m pytest
```

The tests cover KPI calculations, date/numeric validation, churn segment denominators, high-risk rate computation, and CLI output generation. A GitHub Actions workflow runs the test suite on Python 3.10, 3.11, and 3.12.

## Working with the notebooks and Power BI files

- Both notebooks now try `data/raw/` first and retain a Google Colab upload fallback.
- The Task 3 high-risk cell reports aggregate counts instead of printing a full customer-level table. Its rate uses the actual filtered cohort size and churn count.
- Place the source CSVs in the ignored `data/raw/` directory before running the notebooks locally.
- Open `.pbix` files with Power BI Desktop. Dataset paths and credentials may need to be configured on your machine.

## Data quality, privacy, and interpretation

- Use data you are authorized to process. Do not commit confidential or personally identifiable records; local data and `outputs/` are ignored by Git.
- Superstore rows with an invalid order date are excluded and counted. Invalid or missing sales, profit, and quantity values stop the analysis so totals are not silently understated.
- Blank `TotalCharges` is filled with zero only for churn records with zero tenure. Other missing numeric values are left missing.
- Segment churn rates are descriptive. The high-risk profile is a rule-based cohort, **not** a trained prediction model or an individual customer risk score. No causal claim should be inferred from the charts alone.
- The MIT license applies to the project's code and documentation. It does not grant rights to third-party datasets, report content, or any assets embedded in the Power BI files.

## License

The code and documentation in this repository are released under the [MIT License](LICENSE).