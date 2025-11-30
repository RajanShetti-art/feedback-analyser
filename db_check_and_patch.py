"""
db_check_and_patch.py

Database schema inspection and safe patching tool.
- Inspects existing database tables and columns
- Creates missing tables using CREATE TABLE IF NOT EXISTS
- Adds missing columns using ALTER TABLE ... ADD COLUMN IF NOT EXISTS
- Creates safe indexes (IF NOT EXISTS)
- Generates a patch report
- NEVER modifies or deletes existing data
"""

import os
import sys
from datetime import datetime
from typing import List, Dict, Tuple

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    print("ERROR: DATABASE_URL not found in .env file")
    sys.exit(1)


class DatabasePatcher:
    """Safe database schema patching utility."""

    def __init__(self, database_url: str):
        self.database_url = database_url
        self.conn = None
        self.cursor = None
        self.report = []
        self.tables_found = {}
        self.tables_created = []
        self.columns_added = []
        self.indexes_created = []

    def connect(self):
        """Connect to database."""
        try:
            self.conn = psycopg2.connect(self.database_url)
            self.cursor = self.conn.cursor()
            self.report.append("✓ Database connection established")
            return True
        except Exception as e:
            self.report.append(f"✗ Connection failed: {str(e)}")
            return False

    def disconnect(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        self.report.append("✓ Database connection closed")

    def inspect_schema(self):
        """Inspect existing tables and columns."""
        self.report.append("\n=== SCHEMA INSPECTION ===")
        
        try:
            # Get all tables
            self.cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            
            tables = self.cursor.fetchall()
            self.report.append(f"\nFound {len(tables)} existing tables:")
            
            for (table_name,) in tables:
                self.report.append(f"  • {table_name}")
                
                # Get columns for this table
                self.cursor.execute("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = %s
                    ORDER BY ordinal_position
                """, (table_name,))
                
                columns = self.cursor.fetchall()
                self.tables_found[table_name] = {}
                
                for col_name, data_type, is_nullable, col_default in columns:
                    self.tables_found[table_name][col_name] = {
                        'type': data_type,
                        'nullable': is_nullable,
                        'default': col_default
                    }
                    self.report.append(f"    - {col_name}: {data_type}")
                    
        except Exception as e:
            self.report.append(f"✗ Schema inspection failed: {str(e)}")
            return False
        
        return True

    def create_tables(self):
        """Create missing tables."""
        self.report.append("\n=== TABLE CREATION ===")
        
        tables_ddl = [
            ("student", """
                CREATE TABLE IF NOT EXISTS student (
                    student_id SERIAL PRIMARY KEY,
                    student_code VARCHAR(50) UNIQUE,
                    name VARCHAR(255),
                    email VARCHAR(255),
                    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            """),
            
            ("course", """
                CREATE TABLE IF NOT EXISTS course (
                    course_id SERIAL PRIMARY KEY,
                    course_code VARCHAR(50) UNIQUE,
                    course_name VARCHAR(255) NOT NULL,
                    instructor_name VARCHAR(255),
                    semester VARCHAR(20),
                    academic_year VARCHAR(10),
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
            
            ("feedback", """
                CREATE TABLE IF NOT EXISTS feedback (
                    feedback_id SERIAL PRIMARY KEY,
                    student_id INTEGER REFERENCES student(student_id) ON DELETE SET NULL,
                    course_id INTEGER REFERENCES course(course_id) ON DELETE SET NULL,
                    comment TEXT,
                    comment_tsv TSVECTOR,
                    feedback_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    source VARCHAR(50) DEFAULT 'dataset',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
            
            ("sentiment", """
                CREATE TABLE IF NOT EXISTS sentiment (
                    sentiment_id SERIAL PRIMARY KEY,
                    feedback_id INTEGER UNIQUE REFERENCES feedback(feedback_id) ON DELETE CASCADE,
                    sentiment_label VARCHAR(50),
                    confidence FLOAT DEFAULT 0.5,
                    is_suggestion BOOLEAN DEFAULT FALSE,
                    model_used VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
            
            ("aspect", """
                CREATE TABLE IF NOT EXISTS aspect (
                    aspect_id SERIAL PRIMARY KEY,
                    feedback_id INTEGER REFERENCES feedback(feedback_id) ON DELETE CASCADE,
                    aspect_term VARCHAR(100),
                    aspect_category VARCHAR(100),
                    aspect_sentiment VARCHAR(50),
                    confidence FLOAT DEFAULT 0.5,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
            
            ("feedback_audit", """
                CREATE TABLE IF NOT EXISTS feedback_audit (
                    audit_id SERIAL PRIMARY KEY,
                    feedback_id INTEGER NOT NULL,
                    action VARCHAR(50),
                    old_comment TEXT,
                    new_comment TEXT,
                    changed_by VARCHAR(255) DEFAULT 'system',
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
            
            ("issue", """
                CREATE TABLE IF NOT EXISTS issue (
                    issue_id SERIAL PRIMARY KEY,
                    course_id INTEGER NOT NULL REFERENCES course(course_id) ON DELETE CASCADE,
                    issue_type VARCHAR(50),
                    severity VARCHAR(20) DEFAULT 'medium',
                    description TEXT,
                    negative_percentage FLOAT,
                    total_feedback_count INTEGER,
                    trigger_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved BOOLEAN DEFAULT FALSE,
                    resolved_date TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """),
        ]
        
        for table_name, ddl in tables_ddl:
            try:
                self.cursor.execute(ddl)
                self.conn.commit()
                
                if table_name not in self.tables_found:
                    self.tables_created.append(table_name)
                    self.report.append(f"✓ Created table: {table_name}")
                else:
                    self.report.append(f"• Table already exists: {table_name}")
                    
            except Exception as e:
                self.report.append(f"✗ Failed to create {table_name}: {str(e)}")
                self.conn.rollback()

    def add_missing_columns(self):
        """Add missing columns to existing tables."""
        self.report.append("\n=== COLUMN ADDITION ===")
        
        column_specs = {
            "feedback": [
                ("comment_tsv", "TSVECTOR"),
                ("source", "VARCHAR(50) DEFAULT 'dataset'"),
                ("updated_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
            ],
            "sentiment": [
                ("is_suggestion", "BOOLEAN DEFAULT FALSE"),
                ("model_used", "VARCHAR(100)"),
            ],
            "aspect": [
                ("aspect_category", "VARCHAR(100)"),
                ("aspect_sentiment", "VARCHAR(50)"),
            ],
            "issue": [
                ("severity", "VARCHAR(20) DEFAULT 'medium'"),
                ("resolved", "BOOLEAN DEFAULT FALSE"),
                ("resolved_date", "TIMESTAMP"),
            ],
        }
        
        for table_name, columns in column_specs.items():
            if table_name not in self.tables_found:
                continue
                
            for col_name, col_type in columns:
                if col_name in self.tables_found[table_name]:
                    self.report.append(f"• Column already exists: {table_name}.{col_name}")
                else:
                    try:
                        alter_sql = f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS {col_name} {col_type}"
                        self.cursor.execute(alter_sql)
                        self.conn.commit()
                        self.columns_added.append(f"{table_name}.{col_name}")
                        self.report.append(f"✓ Added column: {table_name}.{col_name}")
                    except Exception as e:
                        self.report.append(f"✗ Failed to add {table_name}.{col_name}: {str(e)}")
                        self.conn.rollback()

    def create_indexes(self):
        """Create safe indexes."""
        self.report.append("\n=== INDEX CREATION ===")
        
        indexes = [
            ("idx_feedback_student_id", "CREATE INDEX IF NOT EXISTS idx_feedback_student_id ON feedback(student_id)"),
            ("idx_feedback_course_id", "CREATE INDEX IF NOT EXISTS idx_feedback_course_id ON feedback(course_id)"),
            ("idx_feedback_date", "CREATE INDEX IF NOT EXISTS idx_feedback_date ON feedback(feedback_date DESC)"),
            ("idx_sentiment_feedback_id", "CREATE INDEX IF NOT EXISTS idx_sentiment_feedback_id ON sentiment(feedback_id)"),
            ("idx_sentiment_label", "CREATE INDEX IF NOT EXISTS idx_sentiment_label ON sentiment(sentiment_label)"),
            ("idx_aspect_feedback_id", "CREATE INDEX IF NOT EXISTS idx_aspect_feedback_id ON aspect(feedback_id)"),
            ("idx_aspect_category", "CREATE INDEX IF NOT EXISTS idx_aspect_category ON aspect(aspect_category)"),
            ("idx_issue_course_id", "CREATE INDEX IF NOT EXISTS idx_issue_course_id ON issue(course_id)"),
            ("idx_issue_resolved", "CREATE INDEX IF NOT EXISTS idx_issue_resolved ON issue(resolved)"),
            ("idx_feedback_course_date", "CREATE INDEX IF NOT EXISTS idx_feedback_course_date ON feedback(course_id, feedback_date DESC)"),
        ]
        
        for idx_name, idx_sql in indexes:
            try:
                self.cursor.execute(idx_sql)
                self.conn.commit()
                self.indexes_created.append(idx_name)
                self.report.append(f"✓ Created index: {idx_name}")
            except Exception as e:
                # Index might already exist, which is fine
                self.report.append(f"• Index creation note for {idx_name}: {str(e)[:60]}")

    def generate_report(self):
        """Generate final report."""
        self.report.append("\n" + "="*60)
        self.report.append("DATABASE PATCH SUMMARY")
        self.report.append("="*60)
        self.report.append(f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.report.append(f"\nTables found: {len(self.tables_found)}")
        self.report.append(f"Tables created: {len(self.tables_created)}")
        self.report.append(f"Columns added: {len(self.columns_added)}")
        self.report.append(f"Indexes created: {len(self.indexes_created)}")
        
        if self.tables_created:
            self.report.append(f"\nNew tables: {', '.join(self.tables_created)}")
        if self.columns_added:
            self.report.append(f"\nNew columns: {', '.join(self.columns_added)}")
        if self.indexes_created:
            self.report.append(f"\nNew indexes: {', '.join(self.indexes_created)}")
        
        self.report.append("\nNo data was modified or deleted during this operation.")
        self.report.append("="*60 + "\n")

    def save_report(self, filename: str = "db_patch_report.txt"):
        """Save report to file."""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write('\n'.join(self.report))
            print(f"\n✓ Report saved to {filename}")
            return True
        except Exception as e:
            print(f"✗ Failed to save report: {str(e)}")
            return False

    def print_report(self):
        """Print report to console."""
        print('\n'.join(self.report))

    def run(self):
        """Execute full patch process."""
        print("Starting database patch process...\n")
        
        if not self.connect():
            return False
        
        try:
            self.inspect_schema()
            self.create_tables()
            self.add_missing_columns()
            self.create_indexes()
            self.generate_report()
            self.print_report()
            self.save_report()
            
            return True
            
        except Exception as e:
            self.report.append(f"\n✗ FATAL ERROR: {str(e)}")
            print(f"Fatal error: {str(e)}")
            return False
            
        finally:
            self.disconnect()


def main():
    patcher = DatabasePatcher(DATABASE_URL)
    success = patcher.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
