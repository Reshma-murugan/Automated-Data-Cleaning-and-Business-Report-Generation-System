import os
import sys
import argparse
from typing import Optional
from dotenv import load_dotenv
import pandas as pd

# Import configuration
from config.settings import logger, PIPELINE_CONFIG

# Import pipeline modules
from src.db_init import initialize_database
from src.data_cleaner import DataCleaner
from src.db_storage import insert_cleaned_data
from src.db_query import DataAnalyzer
from src.report_generator import ReportGenerator

def main() -> None:
    """Execute the complete data pipeline"""
    # Load environment variables
    load_dotenv()
    
    # Parse CLI arguments
    parser = argparse.ArgumentParser(
        description="Automated Data Cleaning & Business Report Generation Pipeline"
    )
    parser.add_argument(
        "--input",
        type=str,
        default=os.getenv('RAW_DATA_PATH', 'data/raw/Sample - Superstore.csv'),
        help="Path to the raw input CSV/Excel file (default: data/raw/Sample - Superstore.csv)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=PIPELINE_CONFIG['reports_dir'],
        help="Directory for generated reports (default: reports/)"
    )
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("AUTOMATED DATA CLEANING & BUSINESS REPORTING PIPELINE")
    logger.info("=" * 60)
    
    # Define file paths
    raw_data_path = args.input
    processed_data_dir = PIPELINE_CONFIG['processed_data_dir']
    processed_data_path = os.path.join(processed_data_dir, 'cleaned_superstore.csv')
    
    os.makedirs(processed_data_dir, exist_ok=True)
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Step 1: Initialize Database
    logger.info("[STEP 1/6] Initializing Database Schema...")
    db_ok = initialize_database()
    if not db_ok:
        logger.error("Database initialization failed. Exiting pipeline.")
        sys.exit(1)
        
    # Step 2: Load and Clean Dataset
    logger.info("[STEP 2/6] Running Data Cleaning Pipeline...")
    cleaner = DataCleaner(raw_data_path)
    cleaned_df = cleaner.run_full_cleaning()
    
    if cleaned_df is None or cleaned_df.empty:
        logger.error("Data cleaning failed or returned empty dataset. Exiting pipeline.")
        sys.exit(1)
        
    # Save intermediate cleaned CSV file
    try:
        cleaned_df.to_csv(processed_data_path, index=False, encoding='utf-8')
        logger.info(f"Cleaned dataset saved to: {processed_data_path}")
    except Exception as e:
        logger.warning(f"Failed to save cleaned CSV: {e}")
        
    # Step 3: Store in MySQL
    logger.info("[STEP 3/6] Storing Cleaned Data in MySQL...")
    store_ok = insert_cleaned_data(cleaned_df)
    if not store_ok:
        logger.error("Data insertion into database failed. Exiting pipeline.")
        sys.exit(1)
        
    # Step 4: Run Analytics Engine
    logger.info("[STEP 4/6] Running Data Analysis Engine...")
    analyzer = DataAnalyzer()
    if not analyzer.connect():
        logger.error("Failed to connect to database for analysis. Exiting pipeline.")
        sys.exit(1)
        
    try:
        analytics = analyzer.get_all_analytics()
        logger.info("Analytics successfully computed from MySQL database")
    except Exception as e:
        logger.error(f"Error during data analysis: {e}")
        analyzer.close()
        sys.exit(1)
        
    # Step 5: Report Generation
    logger.info("[STEP 5/6] Generating Professional Business Reports...")
    try:
        # Instantiate report generator with calculated analytics and cleaned DataFrame
        generator = ReportGenerator(analytics, cleaned_df)
        
        # Generate reports
        pdf_path = os.path.join(args.output_dir, 'report.pdf')
        excel_path = os.path.join(args.output_dir, 'report.xlsx')
        
        generator.generate_excel_report(excel_path)
        generator.generate_pdf_report(pdf_path)
        
        logger.info("Reports successfully generated:")
        logger.info(f"PDF: {os.path.abspath(pdf_path)}")
        logger.info(f"Excel: {os.path.abspath(excel_path)}")
    except Exception as e:
        logger.error(f"Error generating reports: {e}")
        analyzer.close()
        sys.exit(1)
        
    # Step 6: Console Dashboard Display
    logger.info("[STEP 6/6] Pipeline Executed Successfully! Executive Dashboard:")
    logger.info("=" * 60)
    logger.info(f"Total Revenue:       ${analytics['total_revenue']:,.2f}")
    logger.info(f"Total Unique Orders: {analytics['total_orders']:,}")
    logger.info(f"Avg Order Value:     ${analytics['avg_order_value']:,.2f}")
    
    top_prod_df = analytics['top_products']
    if top_prod_df is not None and not top_prod_df.empty:
        top_product = top_prod_df.iloc[0]
        logger.info(f"Top Selling Product: {top_product['product_name']} ({int(top_product['total_qty']):,} units)")
        
    best_month_df = analytics['monthly_revenue']
    if best_month_df is not None and not best_month_df.empty:
        best_month_row = best_month_df.loc[best_month_df['monthly_revenue'].idxmax()]
        logger.info(f"Best Performing Month: {best_month_row['month']} (${best_month_row['monthly_revenue']:,.2f})")
    logger.info("=" * 60)
    
    # Close database connection
    analyzer.close()
    logger.info("Pipeline finished successfully!")

if __name__ == "__main__":
    main()
