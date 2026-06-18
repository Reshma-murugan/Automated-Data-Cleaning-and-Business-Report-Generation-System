import logging
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

def setup_logging(log_level=logging.INFO):
    """Configure logging for the entire application"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "pipeline.log"
    
    # Create logger
    logger = logging.getLogger("data_pipeline")
    logger.setLevel(log_level)
    
    # File handler
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Guard against duplicate handlers if this module is re-imported
    if not logger.handlers:
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger

logger = setup_logging()

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'superstore_db'),
}

# Connection pool configuration
DB_POOL_CONFIG = {
    'pool_name': 'data_pipeline_pool',
    'pool_size': int(os.getenv('DB_POOL_SIZE', 5)),
    'pool_reset_session': True,
    'max_retries': int(os.getenv('DB_MAX_RETRIES', 3)),
    'retry_delay': float(os.getenv('DB_RETRY_DELAY', 1.0)),  # seconds
}

# ============================================================================
# PIPELINE CONFIGURATION
# ============================================================================

PIPELINE_CONFIG = {
    'batch_size': int(os.getenv('BATCH_SIZE', 500)),
    'raw_data_dir': os.getenv('RAW_DATA_DIR', 'data/raw'),
    'processed_data_dir': os.getenv('DATA_PROCESSED_DIR', 'data/processed'),
    'reports_dir': os.getenv('REPORT_OUTPUT_DIR', 'reports'),
    'logs_dir': 'logs',
}

# ============================================================================
# ANALYSIS CONFIGURATION
# ============================================================================

ANALYSIS_CONFIG = {
    'top_products_limit': int(os.getenv('TOP_PRODUCTS_LIMIT', 5)),
}

# ============================================================================
# REPORT CONFIGURATION
# ============================================================================

REPORT_CONFIG = {
    'brand_color': '#1B365D',  # Corporate Navy
    'accent_color': '#5C768D',
    'light_bg': '#F0F4F8',
    'border_color': '#CBD5E1',
}

# ============================================================================
# VALIDATION RULES
# ============================================================================

VALIDATION_RULES = {
    'min_quantity': 1,
    'max_quantity': 100000,
    'required_columns': ['Order ID', 'Product Name', 'Quantity', 'Sales', 'Order Date'],
}
