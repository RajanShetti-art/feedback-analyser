"""
migrate_schema.py

Add missing columns to SQLite schema to match CRUD expectations.
"""

import logging
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

engine = create_engine(DATABASE_URL)

# SQL to add missing columns
migration_sql = [
    # Add missing columns to feedback table
    "ALTER TABLE feedback ADD COLUMN comment_tsv TEXT;",
    "ALTER TABLE feedback ADD COLUMN source TEXT DEFAULT 'huggingface';",
    "ALTER TABLE feedback ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    "ALTER TABLE feedback ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    
    # Add missing columns to aspect table
    "ALTER TABLE aspect ADD COLUMN aspect_category TEXT;",
]

try:
    with engine.connect() as conn:
        for sql in migration_sql:
            try:
                logger.info(f"Executing: {sql}")
                conn.execute(text(sql))
            except Exception as e:
                if "duplicate column" in str(e).lower() or "already exists" in str(e).lower():
                    logger.info(f"  ✓ Column already exists")
                else:
                    logger.warning(f"  ⚠️ {e}")
        
        conn.commit()
    
    logger.info("✅ Schema migration complete")
    
except Exception as e:
    logger.error(f"❌ Error: {e}")
