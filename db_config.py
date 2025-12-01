"""
db_config.py

Switch between SQLite and MongoDB backends
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Determine which database to use
USE_MONGODB = os.getenv('USE_MONGODB', 'false').lower() == 'true'

if USE_MONGODB:
    logger.info("🍃 Using MongoDB backend")
    try:
        from mongodb_crud import get_crud_instance, init_collections, DATABASE_CONNECTED as MONGO_CONNECTED
        get_db_instance = get_crud_instance
        
        if MONGO_CONNECTED:
            init_collections()
        
        DB_TYPE = 'mongodb'
    except ImportError:
        logger.warning("⚠️ MongoDB not available, falling back to SQLite")
        from crud import get_crud_instance
        get_db_instance = get_crud_instance
        DB_TYPE = 'sqlite'
else:
    logger.info("📦 Using SQLite backend")
    from crud import get_crud_instance
    get_db_instance = get_crud_instance
    DB_TYPE = 'sqlite'


def get_database():
    """Get database CRUD instance based on configuration."""
    try:
        return get_db_instance()
    except Exception as e:
        logger.error(f"✗ Failed to get database instance: {e}")
        raise
