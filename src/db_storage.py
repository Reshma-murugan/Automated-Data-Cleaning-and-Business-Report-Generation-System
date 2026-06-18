from typing import Optional
from config.database import establish_connection, get_cursor, close_connection
from config.settings import logger, PIPELINE_CONFIG, VALIDATION_RULES
import pandas as pd

def insert_cleaned_data(cleaned_df: pd.DataFrame) -> bool:
    """
    Insert cleaned data into MySQL database with batch commits
    
    Args:
        cleaned_df: Cleaned pandas DataFrame
        
    Returns:
        bool: True if successful, False otherwise
    """
    connection = establish_connection()
    
    if not connection:
        logger.error("Failed to connect to database")
        return False
    
    try:
        cursor = get_cursor(connection)
        
        batch_size = PIPELINE_CONFIG['batch_size']
        logger.info(f"Inserting {len(cleaned_df)} rows into sales_data table (batch size: {batch_size})...")
        
        # SQL insert query
        insert_query = """
            INSERT INTO sales_data (order_id, product_name, quantity, price, order_date)
            VALUES (%s, %s, %s, %s, %s)
        """
        
        rows_inserted = 0
        errors_skipped = 0
        
        # Build normalized column index map for flexible column mapping
        norm_cols = {col.lower().replace(' ', '').replace('_', '').replace('-', ''): col for col in cleaned_df.columns}
        
        min_quantity = VALIDATION_RULES['min_quantity']
        
        for idx, row in cleaned_df.iterrows():
            try:
                # 1. Order ID (alphanumeric string)
                order_id_col = norm_cols.get('orderid')
                if order_id_col:
                    order_id = str(row[order_id_col]).strip()
                else:
                    raise KeyError("Could not find 'Order ID' column")
                
                # 2. Product Name
                product_col = norm_cols.get('productname')
                if product_col:
                    product = str(row[product_col]).strip()
                else:
                    raise KeyError("Could not find 'Product Name' column")
                
                # 3. Quantity (int)
                qty_col = norm_cols.get('quantity')
                quantity = 0
                if qty_col and pd.notna(row[qty_col]):
                    quantity = int(row[qty_col])
                
                # Exclude records with invalid quantities
                if quantity < min_quantity:
                    logger.debug(f"Row {idx} excluded: Quantity {quantity} is invalid (minimum: {min_quantity})")
                    errors_skipped += 1
                    continue
                
                # 4. Price (DECIMAL, unit price)
                price_col = norm_cols.get('price')
                unit_price = 0.0
                if price_col and pd.notna(row[price_col]):
                    unit_price = float(row[price_col])
                else:
                    # If unit price doesn't exist but we have total sales, calculate unit price
                    sales_col = norm_cols.get('sales')
                    if sales_col and pd.notna(row[sales_col]):
                        sales_val = float(row[sales_col])
                        unit_price = sales_val / quantity if quantity > 0 else sales_val
                
                # 5. Order Date (DATE)
                date_col = norm_cols.get('orderdate')
                if date_col and pd.notna(row[date_col]):
                    order_date = row[date_col]
                    if isinstance(order_date, pd.Timestamp) or hasattr(order_date, 'strftime'):
                        order_date_str = order_date.strftime('%Y-%m-%d')
                    else:
                        order_date_str = str(order_date)
                else:
                    raise KeyError("Could not find 'Order Date' column")
                
                cursor.execute(insert_query, (order_id, product, quantity, unit_price, order_date_str))
                rows_inserted += 1
                
                # Commit every N rows for performance
                if rows_inserted % batch_size == 0:
                    connection.commit()
                    logger.debug(f"Inserted {rows_inserted} rows...")
                    
            except Exception as e:
                errors_skipped += 1
                if errors_skipped <= 5:  # Log first 5 errors
                    logger.warning(f"Row {idx} error: {type(e).__name__}: {e}")
                continue
                
        connection.commit()
        
        logger.info(f"Data insertion complete!")
        logger.info(f"Total inserted: {rows_inserted}, Errors skipped: {errors_skipped}")
        
        cursor.close()
        close_connection(connection)
        return True
        
    except Exception as e:
        logger.error(f"Error inserting data: {e}")
        close_connection(connection)
        return False