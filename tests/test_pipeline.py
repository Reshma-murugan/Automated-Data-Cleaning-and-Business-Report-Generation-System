import os
import tempfile
import pandas as pd
import numpy as np
import pytest
from src.data_cleaner import DataCleaner
from src.report_generator import ReportGenerator

@pytest.fixture
def dummy_csv_file():
    """Create a temporary CSV file with dirty data for testing"""
    dirty_data = """Order ID,Product Name,Quantity,Sales,Order Date,Category
CA-2016-152156,bush somerset bookcase,2,261.96,11/8/2016,furniture
CA-2016-152156,bush somerset bookcase,2,261.96,11/8/2016,furniture
CA-2016-138688,office chair,NULL,120.00,6/12/2016,office supplies
US-2015-108966,TABLE,5,NULL,10/11/2015,furniture
US-2015-108966,TABLE,5,150.00,10/11/2015,furniture
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as temp:
        temp.write(dirty_data)
        temp_path = temp.name
    
    yield temp_path
    
    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)

def test_data_cleaner(dummy_csv_file):
    # Instantiate DataCleaner
    cleaner = DataCleaner(dummy_csv_file)
    
    # Run the cleaning pipeline
    cleaned_df = cleaner.run_full_cleaning()
    
    assert cleaned_df is not None
    
    # Verify duplicates are removed (rows with same data like CA-2016-152156 duplicate should be merged)
    # The duplicate CA-2016-152156 row and US-2015-108966 row should be removed.
    assert len(cleaned_df) == 4
    
    # Verify missing value handling
    # The Quantity in row 3 was NULL. Median of [2, 2, 5, 5] = 3.5, filled as float.
    # It should be a number, not NaN.
    assert not cleaned_df['Quantity'].isna().any()
    
    # Verify Sales missing value handling
    # Median of sales values [261.96, 120.00, 150.00] is 150.00.
    assert not cleaned_df['Sales'].isna().any()
    assert any(abs(v - 150.00) < 0.01 for v in cleaned_df['Sales'].values)
    
    # Verify text standardization
    # Product Name should be Title Cased (e.g. Bush Somerset Bookcase)
    # Categories should be Title Cased (e.g. Furniture)
    # IDs should be UPPERCASE (e.g. CA-2016-152156)
    assert 'Bush Somerset Bookcase' in cleaned_df['Product Name'].values
    assert 'Furniture' in cleaned_df['Category'].values
    assert 'CA-2016-152156' in cleaned_df['Order ID'].values
    
    # Verify date conversion
    assert pd.api.types.is_datetime64_any_dtype(cleaned_df['Order Date'])


def test_report_generator():
    # Setup dummy analytics
    dummy_top_products = pd.DataFrame([
        {'product_name': 'Desk Chair', 'total_qty': 10, 'num_orders': 5},
        {'product_name': 'Laptop Stand', 'total_qty': 5, 'num_orders': 3}
    ])
    
    dummy_monthly_revenue = pd.DataFrame([
        {'month': '2026-05', 'monthly_revenue': 1200.00, 'orders': 8},
        {'month': '2026-06', 'monthly_revenue': 2400.00, 'orders': 15}
    ])
    
    dummy_analytics = {
        'total_revenue': 3600.00,
        'total_orders': 23,
        'avg_order_value': 156.52,
        'top_products': dummy_top_products,
        'monthly_revenue': dummy_monthly_revenue
    }
    
    dummy_df = pd.DataFrame([
        {'Order ID': 'CA-2026-001', 'Product Name': 'Desk Chair', 'Quantity': 2, 'Sales': 240.00, 'Order Date': pd.Timestamp('2026-06-01')},
        {'Order ID': 'CA-2026-002', 'Product Name': 'Laptop Stand', 'Quantity': 1, 'Sales': 50.00, 'Order Date': pd.Timestamp('2026-06-02')}
    ])
    
    # Temporary output paths
    temp_excel = os.path.join(tempfile.gettempdir(), 'test_excel_output.xlsx')
    temp_pdf = os.path.join(tempfile.gettempdir(), 'test_pdf_output.pdf')
    
    # Remove existing if any
    for path in [temp_excel, temp_pdf]:
        if os.path.exists(path):
            os.remove(path)
            
    try:
        # Generate reports
        generator = ReportGenerator(dummy_analytics, dummy_df)
        generator.generate_excel_report(temp_excel)
        generator.generate_pdf_report(temp_pdf)
        
        # Verify files were created
        assert os.path.exists(temp_excel)
        assert os.path.getsize(temp_excel) > 0
        assert os.path.exists(temp_pdf)
        assert os.path.getsize(temp_pdf) > 0
    finally:
        # Cleanup
        for path in [temp_excel, temp_pdf]:
            if os.path.exists(path):
                os.remove(path)
