"""
setup_sqlite.py

Simple setup script to initialize SQLite database with schema.
Works without needing PostgreSQL installed.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    print("❌ ERROR: DATABASE_URL not found in .env file")
    sys.exit(1)

print(f"📦 Initializing database: {DATABASE_URL}")

# Create engine
engine = create_engine(DATABASE_URL)

# SQL schema
schema_sql = """
-- Create tables
CREATE TABLE IF NOT EXISTS student (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_code VARCHAR(50) UNIQUE,
    name VARCHAR(255),
    email VARCHAR(255),
    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE IF NOT EXISTS course (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code VARCHAR(50) UNIQUE,
    course_name VARCHAR(255),
    instructor_name VARCHAR(255),
    semester VARCHAR(20),
    academic_year VARCHAR(10),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    comment TEXT,
    feedback_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source TEXT DEFAULT 'system',
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY(student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY(course_id) REFERENCES course(course_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sentiment (
    sentiment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback_id INTEGER NOT NULL UNIQUE,
    sentiment_label VARCHAR(20),
    confidence FLOAT,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(feedback_id) REFERENCES feedback(feedback_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS aspect (
    aspect_id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback_id INTEGER NOT NULL,
    aspect_name VARCHAR(100),
    sentiment VARCHAR(20),
    suggestion TEXT,
    aspect_category VARCHAR(100),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(feedback_id) REFERENCES feedback(feedback_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedback_audit (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback_id INTEGER,
    action VARCHAR(20),
    old_data TEXT,
    new_data TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(feedback_id) REFERENCES feedback(feedback_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS issue (
    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    issue_type VARCHAR(50),
    severity VARCHAR(20),
    description TEXT,
    resolved BOOLEAN DEFAULT 0,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(course_id) REFERENCES course(course_id) ON DELETE CASCADE
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_feedback_student ON feedback(student_id);
CREATE INDEX IF NOT EXISTS idx_feedback_course ON feedback(course_id);
CREATE INDEX IF NOT EXISTS idx_sentiment_feedback ON sentiment(feedback_id);
CREATE INDEX IF NOT EXISTS idx_aspect_feedback ON aspect(feedback_id);
CREATE INDEX IF NOT EXISTS idx_issue_course ON issue(course_id);
"""

try:
    with engine.connect() as conn:
        # Split and execute each statement
        for statement in schema_sql.split(';'):
            if statement.strip():
                conn.execute(text(statement))
        conn.commit()
    
    print("✅ Database initialized successfully!")
    print(f"📁 Database file: feedback_db.sqlite")
    print("\n✨ Next steps:")
    print("1. Run: python bulk_load.py  (to load data)")
    print("2. Run: python -m streamlit run app_streamlit.py  (to start dashboard)")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    sys.exit(1)
