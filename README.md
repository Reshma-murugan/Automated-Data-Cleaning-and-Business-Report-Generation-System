# Automated Data Cleaning and Business Report Generation System (Python + MySQL)

A Python-based automation system that processes raw sales datasets, performs data cleaning using Pandas, stores structured data in MySQL, and generates formatted business reports in PDF and Excel format. 

This system removes manual Excel work by providing a step-by-step data processing pipeline from raw data ingestion to final report generation.

---

## 📈 Project Impact & Summary
* **Measurable Ingestion**: Processed a retail dataset containing approximately 10,000 transaction records and automated data cleaning, analysis, and report generation through a single execution pipeline.
* **Process Improvement**: Replaced manual spreadsheet operations with a modular Python execution workflow, guaranteeing that duplicate records, date format errors, and null values are handled automatically.

---

## 🛠️ Technologies Used

* **Programming Language**: Python (Core logic & scripting)
* **Data Processing**: Pandas (DataFrames & cleansing), NumPy (Numerical operations)
* **Database**: MySQL (Relational storage), mysql-connector-python (Python-to-SQL connection)
* **Report Generation**: OpenPyXL (Multi-sheet Excel styling), ReportLab (Paginated PDF document creation)
* **Testing & Quality**: PyTest (Execution verification), Tempfile (Mocking file environments)
* **Configuration**: Python-dotenv (Environment variables management)

---

## 📌 What This Project Does

In many business teams, sales and transaction data arrives in messy files. Employees often manually clean these files (handling missing cells, deleting duplicates, and fixing dates) before preparing reports. 

This system automates that entire workflow:
1. **Reads Raw Data**: Reads CSV or Excel data sheets using Pandas.
2. **Cleans the Data**: Automatically handles missing fields, removes duplicates, corrects data types (like strings to dates/numbers), and fixes text formatting.
3. **Stores in MySQL**: Inserts the cleaned rows into a structured database table.
4. **Analyzes Data**: Runs basic SQL queries to compute key business insights (like total sales, total orders, and top-selling products).
5. **Generates Reports**: Creates a PDF business report and a styled multi-sheet Excel dashboard automatically.

---

## ⚙️ How the Code Works (Step-by-Step)

```text
Raw CSV/Excel File ──> Python Cleaner (Pandas) ──> MySQL Database ──> SQL Analysis ──> PDF & Excel Reports
```

### 1. Data Cleaning (`src/data_cleaner.py`)
* **Load Data**: Supports both CSV and Excel (`.xlsx`) files.
* **Schema Validation**: Checks if the file contains actual rows and verifies that all required columns (`Order ID`, `Product Name`, `Quantity`, `Sales`, `Order Date`) exist. If any are missing, it stops execution to prevent database errors.
* **Fix Types First**: Converts date columns and numeric columns (like sales and quantity) first. If there are invalid string values like `'NULL'`, they are converted to empty cells (`NaN`).
* **Handle Missing Values**: 
  * For numbers, empty cells are filled with the **median** value of that column.
  * For text, empty cells are filled with the **mode** (most common value) of that column.
* **Remove Duplicates**: Drops rows that are identical.
* **Standardize Text**: Trims extra spaces. Capitalizes descriptive names (Title Case) and keeps transaction codes (like `Order ID`) in consistent uppercase.

### 2. Database Storage (`src/db_storage.py` & `config/schema.py`)
* Creates a table called `sales_data` with columns for `order_id`, `product_name`, `quantity`, `price`, and `order_date`.
* **Database Index**: Uses a basic index on the `order_id` column to make sure queries finding specific orders run quickly.
* **Unit Price Logic**: If the input file only has total Sales and Quantity, the script automatically divides Sales by Quantity to calculate the unit price before saving.

### 3. Business Analysis (`src/db_query.py`)
Uses standard SQL queries to extract metrics:
* **Total Sales**: `SELECT SUM(quantity * price) FROM sales_data`
* **Total Orders**: `SELECT COUNT(DISTINCT order_id) FROM sales_data`
* **Average Order Value**: Calculates total order value grouped by `order_id`, then gets the average.
* **Top Selling Products**: Groups by product name and sums quantity.
* **Monthly Sales**: Groups by year-month to find monthly totals.

### 4. Report Generation (`src/report_generator.py`)
* **Excel Output (`reports/report.xlsx`)**: Creates two tabs. Sheet 1 is a clean "Executive Dashboard" with colored KPI cards and summaries. Sheet 2 contains all the cleaned raw rows.
* **PDF Output (`reports/report.pdf`)**: Generates a professional 2-page document with structured tables for top products and monthly sales, and page numbers.

---

## ⚠️ Challenges Faced

During development, several real-world data issues had to be addressed:
* **Handling Date Formats**: In raw business datasets, dates are often written in different formats (e.g. `MM/DD/YYYY` or `YYYY-MM-DD`). The pipeline converts them to standardized pandas datetime objects before database insertion.
* **Managing Missing Values**: Filling empty fields without biasing the final business analysis. This was solved by using numerical medians (which ignore outliers) and categorical modes.
* **Supporting Alphanumeric Multi-item Orders**: The target database table originally expected integer order IDs and unique constraints. I refactored the schema to use `VARCHAR` and non-unique indexing to support multi-item order entries.
* **Ensuring Clean Data Input**: Checking for missing required columns before writing to the database. This was solved by adding an input validation check before processing to prevent pipeline crashes.

---

## 📁 Project Structure

```text
├── config/
│   ├── database.py       # Database connection details
│   └── schema.py         # MySQL Table & Index definition
├── data/
│   ├── raw/              # Store raw datasets (e.g., Sample - Superstore.csv)
│   └── processed/        # Outputs cleaned CSV file
├── reports/              # Folder where final PDF & Excel reports are saved
├── src/
│   ├── data_cleaner.py   # Code that cleans types, nulls, duplicates, and text
│   ├── db_init.py        # Runs table creation
│   ├── db_storage.py     # Code that inserts clean data into MySQL
│   ├── db_query.py       # SQL queries for analysis
│   └── report_generator.py # Generates PDF and Excel files
├── tests/
│   └── test_pipeline.py  # Code verification tests
├── main.py               # Runs the entire pipeline end-to-end
└── requirements.txt      # Required Python libraries
```

---

## 🚀 How to Run the Project

1. **Setup Environment**: Make sure MySQL is running and configure connection details in a `.env` file:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=retail_sales_db
   ```
2. **Install Libraries**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Execute Pipeline**: Runs the database setup, cleans data, inserts it, and generates the reports:
   ```powershell
   $env:PYTHONPATH='.'
   venv\Scripts\python main.py
   ```
4. **Run Verification Tests**:
   ```powershell
   $env:PYTHONPATH='.'
   venv\Scripts\pytest tests/
   ```

---

