# Data guide

The source CSV datasets are not included in this repository. Place datasets on your machine and pass their paths to the CLI; the project does not fetch data from the internet.

## Superstore sales

The `superstore` command requires these columns (column names are case-sensitive):

- `Order Date`
- `Order ID`
- `Customer ID`
- `Category`
- `Region`
- `Product Name`
- `Sales`
- `Profit`
- `Quantity`

`Discount` is optional and adds a discount-level summary. Date values are parsed as dates. Rows with a blank or invalid `Order Date` are excluded and counted in the quality report. Invalid or missing values in `Sales`, `Profit`, or `Quantity` stop the run so they cannot silently distort totals. Exact duplicate rows are reported but not automatically removed.

## Customer churn

The `churn` command requires a `Churn` column containing `Yes` or `No` (case-insensitive). The analysis recognizes the Telco customer churn column names, including `customerID`, `tenure`, `Contract`, `InternetService`, `PaymentMethod`, `OnlineSecurity`, and `TechSupport`. Missing feature columns are simply omitted from segment comparisons; the high-risk cohort summary is marked unavailable if any of its required fields are missing.

`tenure`, `MonthlyCharges`, and `TotalCharges` are converted to numeric values when present. A blank `TotalCharges` value is changed to zero only when `tenure` is zero; other missing values are left missing. If `customerID` is present, it must be non-empty and unique for this customer-level analysis.

The high-risk cohort is descriptive, based on a fixed combination of contract, internet service, payment method, and support/security options. Its size and churn rate are calculated from the current CSV on every run. It is not a trained model or an individual prediction.

## Outputs and data handling

The commands write aggregate JSON/CSV files to `outputs/` by default. The churn command never writes customer-level records. Keep source files and generated reports local, follow the source dataset's terms, and do not commit personally identifiable or confidential data. The repository's `.gitignore` excludes `data/raw/`, `data/processed/`, and `outputs/` by default.
