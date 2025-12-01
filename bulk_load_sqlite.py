"""
bulk_load_sqlite.py

Load NLPC-UOM dataset from HuggingFace into SQLite database.
Uses SQLAlchemy ORM for database operations.
"""

import os
import sys
import logging
from datetime import datetime
from typing import Optional

from datasets import load_dataset
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    logger.error("❌ DATABASE_URL not found in .env file")
    sys.exit(1)

# Create SQLAlchemy engine
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# ORM Models
class Student(Base):
    __tablename__ = 'student'
    student_id = Column(Integer, primary_key=True)
    student_code = Column(String(50), unique=True)
    name = Column(String(255))
    email = Column(String(255))
    enrollment_date = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

class Course(Base):
    __tablename__ = 'course'
    course_id = Column(Integer, primary_key=True)
    course_code = Column(String(50), unique=True)
    course_name = Column(String(255))
    instructor_name = Column(String(255))
    semester = Column(String(20))
    academic_year = Column(String(10))
    created_date = Column(DateTime, default=datetime.utcnow)

class Feedback(Base):
    __tablename__ = 'feedback'
    feedback_id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('student.student_id'))
    course_id = Column(Integer, ForeignKey('course.course_id'))
    comment = Column(Text)
    feedback_date = Column(DateTime, default=datetime.utcnow)

class Sentiment(Base):
    __tablename__ = 'sentiment'
    sentiment_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id'), unique=True)
    sentiment_label = Column(String(20))
    confidence = Column(Float)
    created_date = Column(DateTime, default=datetime.utcnow)

class Aspect(Base):
    __tablename__ = 'aspect'
    aspect_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id'))
    aspect_name = Column(String(100))
    sentiment = Column(String(20))
    suggestion = Column(Text)
    created_date = Column(DateTime, default=datetime.utcnow)

def load_data():
    """Load NLPC-UOM dataset from HuggingFace."""
    try:
        logger.info("⏳ Loading NLPC-UOM dataset from HuggingFace...")
        dataset = load_dataset('lcc/NLPC_UOM')
        data = dataset['train']
        
        session = SessionLocal()
        loaded_count = 0
        
        logger.info(f"📊 Processing {len(data)} records...")
        
        for idx, record in enumerate(data):
            try:
                # Extract fields
                student_name = record.get('Student', f'Student_{idx}')
                student_code = f"STU{idx:04d}"
                course_name = record.get('Aspect', f'Course_{idx}')
                course_code = f"CRS{idx:04d}"
                comment = record.get('Comment', '')
                
                # Get or create student
                student = session.query(Student).filter_by(student_code=student_code).first()
                if not student:
                    student = Student(
                        student_code=student_code,
                        name=student_name,
                        email=f"{student_code}@university.edu",
                        is_active=True
                    )
                    session.add(student)
                    session.flush()
                
                # Get or create course
                course = session.query(Course).filter_by(course_code=course_code).first()
                if not course:
                    course = Course(
                        course_code=course_code,
                        course_name=course_name,
                        instructor_name="Unknown",
                        semester="Fall",
                        academic_year="2024"
                    )
                    session.add(course)
                    session.flush()
                
                # Create feedback
                feedback = Feedback(
                    student_id=student.student_id,
                    course_id=course.course_id,
                    comment=comment
                )
                session.add(feedback)
                session.flush()
                
                # Add sentiment if available
                if 'Sentiment' in record:
                    sentiment_label = record['Sentiment']
                    sentiment = Sentiment(
                        feedback_id=feedback.feedback_id,
                        sentiment_label=sentiment_label,
                        confidence=0.85
                    )
                    session.add(sentiment)
                
                loaded_count += 1
                
                if (idx + 1) % 100 == 0:
                    logger.info(f"✓ Processed {idx + 1} records...")
                    session.commit()
                
            except Exception as e:
                logger.warning(f"⚠️ Skipping record {idx}: {e}")
                session.rollback()
                continue
        
        session.commit()
        session.close()
        
        logger.info(f"✅ Data loaded successfully! Total records: {loaded_count}")
        return loaded_count
        
    except Exception as e:
        logger.error(f"❌ Error loading data: {e}")
        return 0

if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("BULK LOAD PROCESS - NLPC-UOM Dataset")
    logger.info("=" * 60)
    
    count = load_data()
    
    if count > 0:
        logger.info("\n✨ Next steps:")
        logger.info("1. Run: python populate_sentiment.py  (optional)")
        logger.info("2. Run: python -m streamlit run app_streamlit.py")
    else:
        logger.error("❌ Failed to load data")
        sys.exit(1)
