from typing import Optional, Dict, Any
from config.database import establish_connection, get_cursor, close_connection, get_sqlalchemy_engine
from config.settings import logger, ANALYSIS_CONFIG
import pandas as pd

class DataAnalyzer:
    """
    Query database and perform business analysis
    """
    
    def __init__(self) -> None:
        """Initialize analyzer"""
        self.connection: Optional[object] = None
    
    def connect(self) -> bool:
        """
        Establish database connection
        
        Returns:
            bool: True if connected, False otherwise
        """
        self.connection = establish_connection()
        return self.connection is not None
    
    def close(self) -> None:
        """Close database connection"""
        if self.connection:
            close_connection(self.connection)
    
    def execute_query(self, query: str) -> Optional[pd.DataFrame]:
        """
        Execute SQL query and return results as DataFrame.
        Uses a SQLAlchemy engine as required by pandas 2.x.
        
        Args:
            query: SQL query string
            
        Returns:
            DataFrame with query results or None if failed
        """
        try:
            engine = get_sqlalchemy_engine()
            return pd.read_sql(query, engine)
        except Exception as e:
            logger.error(f"Query error: {e}")
            return None
    
    def get_total_revenue(self) -> float:
        """
        Calculate total revenue (quantity * price)
        
        Returns:
            float: Total revenue
        """
        query = "SELECT SUM(quantity * price) as total_revenue FROM sales_data"
        result = self.execute_query(query)
        return float(result['total_revenue'][0]) if result is not None else 0.0
    
    def get_total_orders(self) -> int:
        """
        Get total number of unique orders
        
        Returns:
            int: Total number of distinct orders
        """
        query = "SELECT COUNT(DISTINCT order_id) as total_orders FROM sales_data"
        result = self.execute_query(query)
        return int(result['total_orders'][0]) if result is not None else 0
    
    def get_top_products(self, limit: int = 5) -> Optional[pd.DataFrame]:
        """
        Get top selling products by quantity
        
        Args:
            limit: Number of top products to retrieve
            
        Returns:
            DataFrame with top products or None if failed
        """
        # Validate limit as a strict integer to prevent SQL injection
        limit = max(1, int(limit))
        query = f"""
            SELECT product_name, SUM(quantity) as total_qty, COUNT(*) as num_orders
            FROM sales_data
            GROUP BY product_name
            ORDER BY total_qty DESC
            LIMIT {limit}
        """
        return self.execute_query(query)
    
    def get_monthly_revenue(self) -> Optional[pd.DataFrame]:
        """
        Get revenue breakdown by month
        
        Returns:
            DataFrame with monthly revenue or None if failed
        """
        query = """
            SELECT 
                DATE_FORMAT(order_date, '%Y-%m') as month,
                SUM(quantity * price) as monthly_revenue,
                COUNT(DISTINCT order_id) as orders
            FROM sales_data
            GROUP BY DATE_FORMAT(order_date, '%Y-%m')
            ORDER BY month
        """
        return self.execute_query(query)
    
    def get_avg_order_value(self) -> float:
        """
        Calculate average order value
        
        Returns:
            float: Average order value
        """
        query = """
            SELECT AVG(order_total) as avg_order_value
            FROM (
                SELECT order_id, SUM(quantity * price) as order_total
                FROM sales_data
                GROUP BY order_id
            ) as orders
        """
        result = self.execute_query(query)
        return float(result['avg_order_value'][0]) if result is not None else 0.0
    
    def get_all_analytics(self) -> Dict[str, Any]:
        """
        Get all analytics metrics
        
        Returns:
            Dict with all analytics data
        """
        limit = ANALYSIS_CONFIG['top_products_limit']
        
        analytics = {
            'total_revenue': self.get_total_revenue(),
            'total_orders': self.get_total_orders(),
            'avg_order_value': self.get_avg_order_value(),
            'top_products': self.get_top_products(limit=limit),
            'monthly_revenue': self.get_monthly_revenue()
        }
        return analytics


if __name__ == "__main__":
    analyzer = DataAnalyzer()
    
    if analyzer.connect():
        logger.info("=" * 60)
        logger.info("BUSINESS ANALYTICS")
        logger.info("=" * 60)
        
        logger.info(f"Total Revenue: ${analyzer.get_total_revenue():,.2f}")
        logger.info(f"Total Orders: {analyzer.get_total_orders()}")
        logger.info(f"Average Order Value: ${analyzer.get_avg_order_value():,.2f}")
        
        logger.info("Top 5 Products:")
        top_products = analyzer.get_top_products()
        if top_products is not None:
            logger.info(top_products.to_string(index=False))
        
        logger.info("Monthly Revenue:")
        monthly = analyzer.get_monthly_revenue()
        if monthly is not None:
            logger.info(monthly.to_string(index=False))
        
        analyzer.close()
    else:
        logger.error("Failed to connect to database")