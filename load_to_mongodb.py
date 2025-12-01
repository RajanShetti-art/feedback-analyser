"""
load_to_mongodb.py

Migrate data from SQLite to MongoDB
"""

import sqlite3
import logging
from datetime import datetime
from mongodb_crud import db, init_collections, DATABASE_CONNECTED

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if not DATABASE_CONNECTED:
    logger.error("✗ MongoDB not available. Please start MongoDB and try again.")
    exit(1)

# Initialize MongoDB collections
if not init_collections():
    logger.error("✗ Failed to initialize collections")
    exit(1)

try:
    # Connect to SQLite
    sqlite_conn = sqlite3.connect('feedback_db.sqlite')
    sqlite_conn.row_factory = sqlite3.Row
    cursor = sqlite_conn.cursor()
    
    logger.info("=" * 50)
    logger.info("MIGRATING DATA FROM SQLITE TO MONGODB")
    logger.info("=" * 50)
    
    # 1. Migrate Students
    logger.info("📚 Migrating students...")
    cursor.execute('SELECT * FROM student')
    students = cursor.fetchall()
    
    for student in students:
        db['student'].insert_one({
            '_id': student['student_id'],
            'student_code': student['student_code'],
            'name': student['name'],
            'email': student['email'],
            'enrollment_date': student['enrollment_date'],
            'is_active': student['is_active']
        })
    logger.info(f"  ✓ Migrated {len(students)} students")
    
    # 2. Migrate Courses
    logger.info("📚 Migrating courses...")
    cursor.execute('SELECT * FROM course')
    courses = cursor.fetchall()
    
    for course in courses:
        db['course'].insert_one({
            '_id': course['course_id'],
            'course_code': course['course_code'],
            'course_name': course['course_name'],
            'instructor_name': course['instructor_name'],
            'semester': course['semester'],
            'academic_year': course['academic_year'],
            'created_date': course['created_date']
        })
    logger.info(f"  ✓ Migrated {len(courses)} courses")
    
    # 3. Migrate Feedback
    logger.info("📝 Migrating feedback...")
    cursor.execute('SELECT * FROM feedback')
    feedbacks = cursor.fetchall()
    
    feedback_map = {}  # Map SQLite IDs to MongoDB IDs
    for feedback in feedbacks:
        result = db['feedback'].insert_one({
            'student_id': feedback['student_id'],
            'course_id': feedback['course_id'],
            'comment': feedback['comment'],
            'feedback_date': feedback['feedback_date'],
            'source': feedback['source'],
            'created_at': feedback['created_at'],
            'updated_at': feedback['updated_at']
        })
        feedback_map[feedback['feedback_id']] = result.inserted_id
    logger.info(f"  ✓ Migrated {len(feedbacks)} feedback entries")
    
    # 4. Migrate Sentiments
    logger.info("😊 Migrating sentiments...")
    cursor.execute('SELECT * FROM sentiment')
    sentiments = cursor.fetchall()
    
    for sentiment in sentiments:
        db['sentiment'].insert_one({
            'feedback_id': feedback_map.get(sentiment['feedback_id']),
            'sentiment_label': sentiment['sentiment_label'],
            'confidence': sentiment['confidence'],
            'created_date': sentiment['created_date']
        })
    logger.info(f"  ✓ Migrated {len(sentiments)} sentiments")
    
    # 5. Migrate Aspects
    logger.info("🏷️  Migrating aspects...")
    cursor.execute('SELECT * FROM aspect')
    aspects = cursor.fetchall()
    
    for aspect in aspects:
        db['aspect'].insert_one({
            'feedback_id': feedback_map.get(aspect['feedback_id']),
            'aspect_name': aspect['aspect_name'],
            'sentiment': aspect['sentiment'],
            'suggestion': aspect['suggestion'],
            'aspect_category': aspect['aspect_category'],
            'created_date': aspect['created_date']
        })
    logger.info(f"  ✓ Migrated {len(aspects)} aspects")
    
    # 6. Migrate Audit logs
    logger.info("📋 Migrating audit logs...")
    cursor.execute('SELECT * FROM feedback_audit')
    audits = cursor.fetchall()
    
    for audit in audits:
        db['feedback_audit'].insert_one({
            'feedback_id': feedback_map.get(audit['feedback_id']),
            'action': audit['action'],
            'old_comment': audit['old_comment'],
            'new_comment': audit['new_comment'],
            'changed_by': audit['changed_by'],
            'changed_at': audit['changed_at']
        })
    logger.info(f"  ✓ Migrated {len(audits)} audit logs")
    
    sqlite_conn.close()
    
    logger.info("=" * 50)
    logger.info("✅ MIGRATION COMPLETE!")
    logger.info("=" * 50)
    
    # Verify migration
    logger.info("\n📊 VERIFICATION:")
    logger.info(f"  Students: {db['student'].count_documents({})}")
    logger.info(f"  Courses: {db['course'].count_documents({})}")
    logger.info(f"  Feedback: {db['feedback'].count_documents({})}")
    logger.info(f"  Sentiments: {db['sentiment'].count_documents({})}")
    logger.info(f"  Aspects: {db['aspect'].count_documents({})}")
    
    logger.info("\n✨ MongoDB is ready! Update app_streamlit.py to use MongoDB instead of SQLite.")
    
except Exception as e:
    logger.error(f"✗ Migration failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
