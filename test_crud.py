"""
test_crud.py

Test CRUD connection and data retrieval.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

print(f"Database URL: {DATABASE_URL}")

# Test direct connection
engine = create_engine(DATABASE_URL)

print("\n" + "="*60)
print("TESTING DATABASE CONNECTION")
print("="*60)

try:
    with engine.connect() as conn:
        # Test basic query
        result = conn.execute(text("SELECT COUNT(*) as count FROM feedback"))
        count = result.scalar()
        print(f"✅ Connected! Feedback count: {count}")
except Exception as e:
    print(f"❌ Connection failed: {e}")
    exit(1)

# Now test CRUD
print("\n" + "="*60)
print("TESTING CRUD CLASS")
print("="*60)

try:
    from crud import get_crud_instance, DATABASE_CONNECTED
    
    print(f"DATABASE_CONNECTED status: {DATABASE_CONNECTED}")
    
    if DATABASE_CONNECTED:
        crud = get_crud_instance()
        print(f"✅ CRUD instance created: {crud}")
        
        # Test sentiment_summary
        print("\nTesting sentiment_summary(1)...")
        result = crud.sentiment_summary(1)
        print(f"Result: {result}")
        
        # Test direct query
        print("\nTesting direct query...")
        from sqlalchemy import func
        total_feedback = crud.session.query(func.count()).select_from(__import__('crud').Feedback).scalar()
        print(f"Total feedback via CRUD: {total_feedback}")
        
        crud.close()
    else:
        print("❌ DATABASE_CONNECTED is False - database not available")
        
except Exception as e:
    print(f"❌ CRUD error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("DETAILED DATA CHECK")
print("="*60)

# Direct SQLite query
import sqlite3
conn = sqlite3.connect("feedback_db.sqlite")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM course")
courses = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM student")
students = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM feedback")
feedbacks = cursor.fetchone()[0]

print(f"\nDirect SQLite query:")
print(f"  Courses: {courses}")
print(f"  Students: {students}")
print(f"  Feedbacks: {feedbacks}")

# Check sentiment summary manually
cursor.execute("""
    SELECT s.sentiment_label, COUNT(*) as count
    FROM feedback f
    LEFT JOIN sentiment s ON f.feedback_id = s.feedback_id
    WHERE f.course_id = 1
    GROUP BY s.sentiment_label
""")
results = cursor.fetchall()
print(f"\nSentiment breakdown for course 1: {results}")

cursor.execute("SELECT COUNT(DISTINCT comment) FROM feedback")
unique_comments = cursor.fetchone()[0]
print(f"Unique feedback comments: {unique_comments}")

conn.close()
