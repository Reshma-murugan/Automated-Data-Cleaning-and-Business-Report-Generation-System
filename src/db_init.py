from typing import Optional
from config.database import establish_connection, get_cursor, close_connection
from config.schema import CREATE_TABLE_SALES
from config.settings import logger

def initialize_database() -> bool:
    """
    Initialize the database by creating tables
    
    Returns:
        bool: True if successful, False otherwise
    """
    connection = establish_connection()
    
    if not connection:
        logger.error("Failed to connect to database")
        return False
    
    try:
        cursor = get_cursor(connection)
        
        # Ensure table exists first
        logger.info("Creating sales_data table if it doesn't exist...")
        cursor.execute(CREATE_TABLE_SALES)
        
        # Clear existing data without destroying the schema (safer than DROP TABLE)
        logger.info("Truncating existing data from sales_data table...")
        cursor.execute("TRUNCATE TABLE sales_data")
        logger.info("sales_data table ready (schema intact, data cleared)")
        
        connection.commit()
        logger.info("Database initialized successfully!")
        
        cursor.close()
        close_connection(connection)
        return True
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        close_connection(connection)
        return False

if __name__ == "__main__":
    initialize_database()