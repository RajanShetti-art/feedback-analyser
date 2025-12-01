"""
inspect_database.py

Directly inspect SQLite database to verify data is stored.
"""

import sqlite3
from pathlib import Path

db_path = Path("feedback_db.sqlite")

if not db_path.exists():
    print("❌ Database file not found!")
    exit(1)

print("=" * 70)
print("DATABASE INSPECTION")
print("=" * 70)

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# Get all tables
print("\n📋 TABLES IN DATABASE:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
for table in tables:
    print(f"  ✓ {table[0]}")

print("\n" + "=" * 70)
print("DATA COUNT BY TABLE")
print("=" * 70)

for table in tables:
    table_name = table[0]
    cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
    count = cursor.fetchone()[0]
    print(f"\n{table_name}: {count} rows")
    
    # Show sample data
    cursor.execute(f"SELECT * FROM {table_name} LIMIT 3;")
    rows = cursor.fetchall()
    
    if rows:
        # Get column names
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = [col[1] for col in cursor.fetchall()]
        print(f"  Columns: {', '.join(columns)}")
        
        print(f"  Sample rows:")
        for i, row in enumerate(rows, 1):
            print(f"    Row {i}: {row}")

# Summary
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)

cursor.execute("SELECT COUNT(*) FROM student;")
students = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM course;")
courses = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM feedback;")
feedbacks = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM sentiment;")
sentiments = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM aspect;")
aspects = cursor.fetchone()[0]

print(f"""
✅ Database Status:
   • Students: {students}
   • Courses: {courses}
   • Feedback Entries: {feedbacks}
   • Sentiments: {sentiments}
   • Aspects: {aspects}
   
📊 Data Relationship:
   • Average feedback per student: {feedbacks/students:.1f} if students > 0 else 0
   • Students provided feedback: {students if feedbacks > 0 else 0}
""")

# Check specific data
print("\n" + "=" * 70)
print("SAMPLE DATA DETAIL")
print("=" * 70)

print("\n📚 All Courses:")
cursor.execute("SELECT * FROM course;")
for row in cursor.fetchall():
    print(f"  ID: {row[0]}, Code: {row[1]}, Name: {row[2]}")

print("\n👥 First 5 Students:")
cursor.execute("SELECT * FROM student LIMIT 5;")
for row in cursor.fetchall():
    print(f"  ID: {row[0]}, Code: {row[1]}, Name: {row[2]}")

print("\n💬 First 3 Feedback Entries:")
cursor.execute("""
    SELECT f.feedback_id, f.student_id, f.course_id, f.comment, s.sentiment_label
    FROM feedback f
    LEFT JOIN sentiment s ON f.feedback_id = s.feedback_id
    LIMIT 3;
""")
for row in cursor.fetchall():
    feedback_id, student_id, course_id, comment, sentiment = row
    print(f"\n  Feedback #{feedback_id}:")
    print(f"    Student: {student_id}, Course: {course_id}")
    print(f"    Sentiment: {sentiment}")
    print(f"    Comment: {comment[:80] if comment else 'N/A'}...")

# Verify data integrity
print("\n" + "=" * 70)
print("DATA INTEGRITY CHECKS")
print("=" * 70)

# Check orphaned feedback
cursor.execute("""
    SELECT COUNT(*) FROM feedback f 
    WHERE f.student_id NOT IN (SELECT student_id FROM student)
""")
orphaned_students = cursor.fetchone()[0]

cursor.execute("""
    SELECT COUNT(*) FROM feedback f 
    WHERE f.course_id NOT IN (SELECT course_id FROM course)
""")
orphaned_courses = cursor.fetchone()[0]

cursor.execute("""
    SELECT COUNT(*) FROM sentiment s 
    WHERE s.feedback_id NOT IN (SELECT feedback_id FROM feedback)
""")
orphaned_sentiments = cursor.fetchone()[0]

print(f"""
Orphaned Records Check:
   • Feedback with missing students: {orphaned_students}
   • Feedback with missing courses: {orphaned_courses}
   • Sentiments with missing feedback: {orphaned_sentiments}
   
Status: {'✅ DATA INTEGRITY OK' if all([orphaned_students==0, orphaned_courses==0, orphaned_sentiments==0]) else '❌ DATA INTEGRITY ISSUES FOUND'}
""")

conn.close()

print("\n" + "=" * 70)
print("✨ DATABASE INSPECTION COMPLETE")
print("=" * 70)
