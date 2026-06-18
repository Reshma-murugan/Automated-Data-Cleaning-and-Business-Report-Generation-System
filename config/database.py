import mysql.connector
from mysql.connector import Error, pooling
from typing import Optional, Any
import time
import logging
from urllib.parse import quote_plus
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from config.settings import DB_CONFIG, DB_POOL_CONFIG, logger

# Initialize connection pool
_connection_pool: Optional[pooling.MySQLConnectionPool] = None

def _init_connection_pool() -> pooling.MySQLConnectionPool:
    """Initialize MySQL connection pool with retry logic"""
    global _connection_pool
    
    if _connection_pool is not None:
        return _connection_pool
    
    pool_config = {
        'host': DB_CONFIG['host'],
        'port': DB_CONFIG['port'],
        'user': DB_CONFIG['user'],
        'password': DB_CONFIG['password'],
        'database': DB_CONFIG['database'],
        'pool_name': DB_POOL_CONFIG['pool_name'],
        'pool_size': DB_POOL_CONFIG['pool_size'],
        'pool_reset_session': DB_POOL_CONFIG['pool_reset_session'],
    }
    
    max_retries = DB_POOL_CONFIG['max_retries']
    retry_delay = DB_POOL_CONFIG['retry_delay']
    
    for attempt in range(max_retries):
        try:
            _connection_pool = pooling.MySQLConnectionPool(**pool_config)
            logger.info(f"✅ Connection pool initialized with {DB_POOL_CONFIG['pool_size']} connections")
            return _connection_pool
        except Error as e:
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ Connection pool initialization failed (attempt {attempt + 1}/{max_retries}): {e}")
                time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
            else:
                logger.error(f"❌ Failed to initialize connection pool after {max_retries} attempts: {e}")
                raise

def establish_connection(retry: bool = True) -> Optional[mysql.connector.MySQLConnection]:
    """
    Establish a connection to MySQL database using connection pool
    
    Args:
        retry: Whether to retry on connection failure
        
    Returns:
        Connection object or None if failed
    """
    max_retries = DB_POOL_CONFIG['max_retries'] if retry else 1
    retry_delay = DB_POOL_CONFIG['retry_delay']
    
    for attempt in range(max_retries):
        try:
            pool = _init_connection_pool()
            connection = pool.get_connection()
            
            if connection.is_connected():
                logger.debug(f"✅ Connected to MySQL database: {DB_CONFIG['database']}")
                return connection
        except Error as e:
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ Connection attempt {attempt + 1}/{max_retries} failed: {e}")
                time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
            else:
                logger.error(f"❌ Failed to establish connection after {max_retries} attempts: {e}")
                return None
    
    return None

def get_cursor(connection: mysql.connector.MySQLConnection) -> Optional[Cursor]:
    """
    Get cursor from connection
    
    Args:
        connection: MySQL connection object
        
    Returns:
        Cursor object or None if failed
    """
    if connection and connection.is_connected():
        try:
            return connection.cursor()
        except Error as e:
            logger.error(f"❌ Error creating cursor: {e}")
            return None
    return None

def close_connection(connection: mysql.connector.MySQLConnection) -> None:
    """
    Close database connection
    
    Args:
        connection: MySQL connection object to close
    """
    if connection and connection.is_connected():
        try:
            connection.close()
            logger.debug("✅ Database connection closed")
        except Error as e:
            logger.warning(f"⚠️ Error closing connection: {e}")


# SQLAlchemy engine (used by pd.read_sql in pandas 2.x)
_sqlalchemy_engine: Optional[Engine] = None

def get_sqlalchemy_engine() -> Engine:
    """
    Return a SQLAlchemy engine for use with pd.read_sql().
    Pandas 2.x requires a SQLAlchemy-compatible connection instead of a
    raw mysql-connector connection.

    Returns:
        SQLAlchemy Engine instance
    """
    global _sqlalchemy_engine
    if _sqlalchemy_engine is not None:
        return _sqlalchemy_engine

    url = (
        f"mysql+mysqlconnector://{quote_plus(DB_CONFIG['user'])}:{quote_plus(DB_CONFIG['password'])}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    )
    _sqlalchemy_engine = create_engine(url, pool_pre_ping=True)
    logger.debug("✅ SQLAlchemy engine created")
    return _sqlalchemy_engine
