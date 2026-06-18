import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Dict, Any
import os

from config.settings import logger, VALIDATION_RULES

class DataCleaner:
    """
    Handles all data cleaning operations
    """
    
    def __init__(self, file_path: str) -> None:
        """Initialize with dataset path"""
        self.file_path = file_path
        self.df: Optional[pd.DataFrame] = None
        self.original_row_count: int = 0
    
    def load_data(self) -> Optional[pd.DataFrame]:
        """Load CSV or Excel file into pandas DataFrame"""
        if not os.path.exists(self.file_path):
            logger.error(f"File not found at {self.file_path}")
            return None

        if self.file_path.endswith(('.xlsx', '.xls')):
            try:
                self.df = pd.read_excel(self.file_path)
                self.original_row_count = len(self.df)
                logger.info(f"Excel data loaded: {self.original_row_count} rows")
                logger.debug(f"Columns: {list(self.df.columns)}")
                return self.df
            except Exception as e:
                logger.error(f"Error loading Excel file: {e}")
                return None

        encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
        for encoding in encodings:
            try:
                self.df = pd.read_csv(self.file_path, encoding=encoding)
                self.original_row_count = len(self.df)
                logger.info(f"Data loaded: {self.original_row_count} rows (encoding: {encoding})")
                logger.debug(f"Columns: {list(self.df.columns)}")
                return self.df
            except Exception as e:
                continue
        
        logger.error("Error loading data: Could not load with any encoding")
        return None

    def handle_missing_values(self) -> Optional[pd.DataFrame]:
        """Handle missing/null values"""
        logger.info("Handling missing values...")
        
        # For numerical columns: fill with median
        numerical_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            missing_count = self.df[col].isna().sum()
            if missing_count > 0:
                median_val = self.df[col].median()
                self.df[col] = self.df[col].fillna(median_val)
                logger.debug(f"{col}: Filled {missing_count} values with median ({median_val})")
        
        # For categorical columns: fill with mode
        categorical_cols = self.df.select_dtypes(include=['object', 'string']).columns
        for col in categorical_cols:
            missing_count = self.df[col].isna().sum()
            if missing_count > 0:
                mode_val = self.df[col].mode()[0] if not self.df[col].mode().empty else "Unknown"
                self.df[col] = self.df[col].fillna(mode_val)
                logger.debug(f"{col}: Filled {missing_count} values with mode ({mode_val})")
        
        logger.info("Missing values handled successfully")
        return self.df
    
    def remove_duplicates(self) -> Optional[pd.DataFrame]:
        """Remove duplicate rows"""
        logger.info("Removing duplicates...")
        
        before_count = len(self.df)
        self.df.drop_duplicates(inplace=True)
        after_count = len(self.df)
        duplicates_removed = before_count - after_count
        
        if duplicates_removed > 0:
            logger.info(f"Removed {duplicates_removed} duplicate rows")
        else:
            logger.info("No duplicates found")
        
        return self.df
    
    def fix_data_types(self) -> Optional[pd.DataFrame]:
        """Fix and standardize data types"""
        logger.info("Fixing data types...")
        
        # Map column names more flexibly (case-insensitive and ignore spaces/underscores/dashes)
        normalized_cols = {col.lower().replace(' ', '').replace('_', '').replace('-', ''): col for col in self.df.columns}
        
        # Try to convert numerical columns
        numeric_candidates = ['quantity', 'price', 'amount', 'value', 'cost', 'sales']
        for candidate in numeric_candidates:
            if candidate in normalized_cols:
                col = normalized_cols[candidate]
                try:
                    self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
                    logger.debug(f"{col}: Converted to numeric")
                except Exception as e:
                    logger.warning(f"Failed to convert {col} to numeric: {e}")
        
        # Try to convert date columns
        date_candidates = ['date', 'orderdate', 'purchasedate', 'createdat', 'shipdate']
        for candidate in date_candidates:
            if candidate in normalized_cols:
                col = normalized_cols[candidate]
                try:
                    self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
                    logger.debug(f"{col}: Converted to datetime")
                except Exception as e:
                    logger.warning(f"Failed to convert {col} to datetime: {e}")
        
        logger.info("Data types fixed successfully")
        return self.df
    
    def standardize_text(self) -> Optional[pd.DataFrame]:
        """Standardize text values (trim whitespace, consistent casing)"""
        logger.info("Standardizing text values...")
        
        text_cols = self.df.select_dtypes(include=['object', 'string']).columns
        
        for col in text_cols:
            norm_col = col.lower().replace(' ', '').replace('_', '').replace('-', '')
            
            # Skip standardizing if it is a date column (which might still be formatted as string)
            if 'date' in norm_col:
                continue
                
            try:
                # If it's an ID column, standardize to UPPERCASE to preserve code prefixes (e.g., CA-2016-152156)
                if 'id' in norm_col:
                    self.df[col] = self.df[col].astype(str).str.strip().str.upper()
                    logger.debug(f"{col}: Standardized to UPPERCASE")
                else:
                    self.df[col] = self.df[col].astype(str).str.strip().str.title()
                    logger.debug(f"{col}: Standardized to Title Case")
            except Exception as e:
                logger.warning(f"Failed to standardize text in {col}: {e}")
        
        logger.info("Text standardization complete")
        return self.df
    
    def validate_data(self) -> Optional[pd.DataFrame]:
        """Validate data quality — remove rows with negative values only in columns that
        must always be non-negative (quantity, price, sales). Profit can legitimately be
        negative (a loss) and is only logged as a warning, not filtered."""
        logger.info("Validating data quality...")

        issues_found = 0
        rows_before = len(self.df)

        # Columns where negative values are genuinely invalid
        always_positive_keywords = ['quantity', 'price', 'sales', 'revenue', 'cost', 'amount']

        normalized_cols = {
            col.lower().replace(' ', '').replace('_', '').replace('-', ''): col
            for col in self.df.columns
        }

        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            norm = col.lower().replace(' ', '').replace('_', '').replace('-', '')
            negative_count = (self.df[col] < 0).sum()
            if negative_count == 0:
                continue

            if any(kw in norm for kw in always_positive_keywords):
                # These should never be negative — remove the bad rows
                logger.warning(
                    f"{col}: Found {negative_count} negative values — removing affected rows"
                )
                self.df = self.df[self.df[col] >= 0]
                issues_found += negative_count
            else:
                # e.g. Profit/Discount — negative is a valid business value, just warn
                logger.warning(
                    f"{col}: Found {negative_count} negative values (kept — may be valid, e.g. loss/discount)"
                )

        rows_removed = rows_before - len(self.df)
        if rows_removed > 0:
            logger.info(f"Removed {rows_removed} rows with invalid negative values")

        # Check for zero quantity
        if 'quantity' in normalized_cols:
            col = normalized_cols['quantity']
            zero_count = (self.df[col] == 0).sum()
            if zero_count > 0:
                logger.warning(f"{col}: Found {zero_count} zero-quantity rows")
                issues_found += zero_count

        if issues_found == 0:
            logger.info("Data validation passed - no critical issues found")
        else:
            logger.warning(f"Data validation complete - {issues_found} issues flagged")

        return self.df
    
    def get_cleaning_report(self) -> Dict[str, Any]:
        """Generate cleaning report"""
        cleaned_row_count = len(self.df)
        rows_removed = self.original_row_count - cleaned_row_count
        
        report = {
            'original_rows': self.original_row_count,
            'cleaned_rows': cleaned_row_count,
            'rows_removed': rows_removed,
            'columns': list(self.df.columns),
            'data_types': self.df.dtypes.to_dict()
        }
        
        return report
    
    def validate_input(self) -> bool:
        """
        Validate input file format, emptiness, and check if required columns exist.
        """
        logger.info("Validating input file structure...")
        
        # 1. Check if file exists/is empty
        if self.df is None or self.df.empty:
            logger.error("Dataset is empty or could not be loaded")
            return False
            
        # 2. Check file format (Excel or CSV)
        if not self.file_path.endswith(('.csv', '.xlsx', '.xls')):
            logger.error("Invalid file format. Only CSV and Excel files are supported")
            return False
            
        # 3. Check for required columns
        normalized_cols = [col.lower().replace(' ', '').replace('_', '').replace('-', '') for col in self.df.columns]
        required_fields = ['orderid', 'productname', 'quantity', 'sales', 'orderdate']
        
        missing_fields = []
        for field in required_fields:
            if field not in normalized_cols:
                missing_fields.append(field)
                
        if missing_fields:
            logger.error(f"Missing required columns: {missing_fields}")
            return False
            
        logger.info("Input validation passed: File structure and required columns are valid")
        return True
    
    def run_full_cleaning(self) -> Optional[pd.DataFrame]:
        """Run complete cleaning pipeline"""
        logger.info("=" * 60)
        logger.info("STARTING DATA CLEANING PIPELINE")
        logger.info("=" * 60)
        
        self.load_data()
        
        if self.df is None:
            return None
            
        if not self.validate_input():
            self.df = None
            return None
        
        # Convert data types first so that messily formatted numeric values become NaN
        # and can be correctly filled with median, while date columns are parsed.
        self.fix_data_types()
        self.handle_missing_values()
        self.remove_duplicates()
        self.standardize_text()
        self.validate_data()
        
        # Log cleaning summary report
        report = self.get_cleaning_report()
        logger.info("=" * 60)
        logger.info("DATA CLEANING COMPLETE")
        logger.info(f"   Original rows : {report['original_rows']}")
        logger.info(f"   Cleaned rows  : {report['cleaned_rows']}")
        logger.info(f"   Rows removed  : {report['rows_removed']}")
        logger.info("=" * 60)
        
        return self.df



if __name__ == "__main__":
    # Example usage
    cleaner = DataCleaner('data/raw/Sample - Superstore.csv')
    cleaned_df = cleaner.run_full_cleaning()
    
    if cleaned_df is not None:
        print("\n✅ Cleaned data sample:")
        print(cleaned_df.head())