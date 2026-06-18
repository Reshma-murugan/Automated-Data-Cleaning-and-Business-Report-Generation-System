# Project Flow & Architecture Reference

This document provides a technical walkthrough of the **Automated Data Cleaning and Business Report Generation System** execution pipeline.

---

## 🌐 System Architecture

```mermaid
graph TD
    A[Raw Data File: CSV/Excel] -->|Read & Validate| B(DataCleaner)
    B -->|Clean & Format| C[Processed CSV File]
    B -->|In-Memory Cleaned DataFrame| D[db_storage]
    D -->|Filtered & Batched Insert| E[(MySQL Database)]
    E -->|Execute Analytical SQL Queries| F(DataAnalyzer)
    F -->|Return Computed Metrics| G[ReportGenerator]
    G -->|Generate Styled Dashboard & Tables| H[Excel Report: report.xlsx]
    G -->|Generate Formatted Pages & KPIs| I[PDF Report: report.pdf]
```

---

## ⚙️ Step-by-Step Pipeline Execution

The entire pipeline is run end-to-end via [main.py](main.py) through the `main()` entry function.

### Step 1: Database Initialization
* **Source Module**: [src/db_init.py](src/db_init.py)
* **Function**: `initialize_database()`
* **Details**:
  * Loads connection settings from `.env` via [config/database.py](config/database.py).
  * Safely drops any existing `sales_data` table to start fresh.
  * Re-creates the `sales_data` table using the schema defined in [config/schema.py](config/schema.py).
  * Adds a non-unique index to `order_id` to optimize retrieval times.

### Step 2: Data Loading & Cleaning
* **Source Module**: [src/data_cleaner.py](src/data_cleaner.py)
* **Class**: `DataCleaner`
* **Method**: `run_full_cleaning()`
* **Details**:
  * Ingests files (CSV or Excel) from [data/raw/](data/raw/).
  * Performs structural validation to ensure required fields (`Order ID`, `Product Name`, `Quantity`, `Sales`, `Order Date`) exist.
  * Standardizes date formats and parses numeric types.
  * Replaces missing numeric values with the column **median** (ignores outliers).
  * Replaces missing categorical values with the column **mode** (most common text value).
  * Drops identical duplicate records.
  * Standardizes string casing (IDs to uppercase, labels to title case) and trims whitespace.
  * Saves an intermediate cleaned CSV to [data/processed/cleaned_superstore.csv](data/processed/cleaned_superstore.csv).

### Step 3: MySQL Ingestion
* **Source Module**: [src/db_storage.py](src/db_storage.py)
* **Function**: `insert_cleaned_data()`
* **Details**:
  * Reads the cleaned Pandas DataFrame.
  * Validates data rules (excludes rows where quantity is $\le 0$).
  * Derives unit price if not provided by calculating `Sales / Quantity`.
  * Inserts rows using batched commits (every 500 rows) for performance.

### Step 4: Analytical Calculations
* **Source Module**: [src/db_query.py](src/db_query.py)
* **Class**: `DataAnalyzer`
* **Method**: `get_all_analytics()`
* **Details**:
  * Connects to MySQL to run key business intelligence SQL queries:
    * **Total Revenue**: `SUM(quantity * price)`
    * **Total Orders**: `COUNT(DISTINCT order_id)`
    * **Average Order Value**: Average of order-level totals.
    * **Top 5 Products**: Grouped by quantity sold.
    * **Monthly Revenue**: Grouped by year-month (`YYYY-MM`).

### Step 5: Document Generation
* **Source Module**: [src/report_generator.py](src/report_generator.py)
* **Class**: `ReportGenerator`
* **Details**:
  * **Excel Output (`reports/report.xlsx`)**: Creates a styled spreadsheet.
    * *Executive Dashboard Tab*: Incorporates KPI cards, top products, and monthly trends using brand colors (`#1B365D`).
    * *Cleaned Data Tab*: Formats raw columns, applies currency masks, and auto-fits columns.
  * **PDF Output (`reports/report.pdf`)**: Generates a paginated business document using ReportLab.
    * Incorporates custom header and footer styling, page numbering (`Page X of Y` computed dynamically), and tables for top selling products and monthly breakdowns.

### Step 6: Console Dashboard Summary
* **Source Module**: [main.py](main.py)
* **Details**: Prints an executive summary directly to the terminal showing final calculated KPIs and outputs links to the generated documents.
