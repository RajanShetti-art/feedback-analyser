"""
load_from_api.py

Download student feedback data directly from HuggingFace API and load into SQLite.
Uses the HuggingFace datasets server API for direct access without needing datasets library.
"""

import os
import sys
import logging
import requests
from datetime import datetime, timedelta
import random
from typing import List, Dict, Any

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

# Create engine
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
    enrollment_date = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)

class Course(Base):
    __tablename__ = 'course'
    course_id = Column(Integer, primary_key=True)
    course_code = Column(String(50), unique=True)
    course_name = Column(String(255))
    instructor_name = Column(String(255))
    semester = Column(String(20))
    academic_year = Column(String(10))
    created_date = Column(DateTime, default=datetime.now)

class Feedback(Base):
    __tablename__ = 'feedback'
    feedback_id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('student.student_id'))
    course_id = Column(Integer, ForeignKey('course.course_id'))
    comment = Column(Text)
    feedback_date = Column(DateTime, default=datetime.now)

class Sentiment(Base):
    __tablename__ = 'sentiment'
    sentiment_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id'), unique=True)
    sentiment_label = Column(String(20))
    confidence = Column(Float)
    created_date = Column(DateTime, default=datetime.now)

class Aspect(Base):
    __tablename__ = 'aspect'
    aspect_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id'))
    aspect_name = Column(String(100))
    sentiment = Column(String(20))
    suggestion = Column(Text)
    created_date = Column(DateTime, default=datetime.now)


def get_dataset_info(dataset_name: str) -> Dict[str, Any]:
    """Get dataset configuration and split information."""
    try:
        url = f"https://datasets-server.huggingface.co/splits?dataset={dataset_name}"
        logger.info(f"📡 Fetching dataset info: {dataset_name}")
        
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        logger.info(f"✓ Available splits: {data}")
        return data
        
    except Exception as e:
        logger.error(f"❌ Error fetching dataset info: {e}")
        return None


def get_first_rows(dataset_name: str, config: str = "default", split: str = "train", limit: int = 100) -> List[Dict]:
    """Download first N rows from HuggingFace dataset."""
    try:
        url = f"https://datasets-server.huggingface.co/first-rows?dataset={dataset_name}&config={config}&split={split}"
        logger.info(f"📡 Downloading data from {dataset_name}/{split}...")
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        rows = data.get('rows', [])
        
        logger.info(f"✓ Downloaded {len(rows)} rows")
        return rows[:limit]
        
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Error downloading data: {e}")
        return []


def load_data_from_api():
    """Load data from HuggingFace API and populate database."""
    dataset_name = "NLPC-UOM/Student_feedback_analysis_dataset"
    
    # Step 1: Get dataset info
    logger.info("\n" + "="*60)
    logger.info("STEP 1: Get Dataset Information")
    logger.info("="*60)
    
    dataset_info = get_dataset_info(dataset_name)
    if not dataset_info:
        logger.warning("⚠️ Could not fetch dataset info, trying train split anyway...")
    
    # Step 2: Download rows
    logger.info("\n" + "="*60)
    logger.info("STEP 2: Download Data")
    logger.info("="*60)
    
    rows = get_first_rows(dataset_name, split="train", limit=100)
    
    if not rows:
        logger.error("❌ No data downloaded")
        return 0
    
    # Step 3: Parse and insert
    logger.info("\n" + "="*60)
    logger.info("STEP 3: Parse and Insert into Database")
    logger.info("="*60)
    
    session = SessionLocal()
    feedback_count = 0
    
    try:
        # Get or create courses
        courses = {}
        course_names = set()
        
        for row in rows:
            # Extract course information
            course_name = row.get('Aspect', row.get('Course', 'General Course'))
            course_names.add(course_name)
        
        logger.info(f"📚 Creating {len(course_names)} courses...")
        for idx, course_name in enumerate(course_names):
            course_code = f"CRS{idx:03d}"
            course = Course(
                course_code=course_code,
                course_name=course_name[:100],
                instructor_name="HuggingFace Dataset",
                semester="Fall",
                academic_year="2024"
            )
            session.add(course)
            courses[course_name] = course
        
        session.commit()
        logger.info(f"✓ {len(courses)} courses created")
        
        # Get or create students
        logger.info("👥 Creating students...")
        students = {}
        student_count = 0
        
        for row in rows:
            student_name = row.get('Student', f'Student_{student_count}')
            if student_name not in students:
                student_code = f"STU{student_count:04d}"
                student = Student(
                    student_code=student_code,
                    name=str(student_name)[:100],
                    email=f"{student_code}@university.edu",
                    is_active=True
                )
                session.add(student)
                students[student_name] = student
                student_count += 1
        
        session.commit()
        logger.info(f"✓ {len(students)} students created")
        
        # Insert feedback
        logger.info("💬 Creating feedback entries...")
        
        for idx, row in enumerate(rows):
            try:
                student_name = row.get('Student', f'Student_0')
                course_name = row.get('Aspect', row.get('Course', 'General Course'))
                comment = row.get('Comment', row.get('Feedback', ''))
                
                if not comment:
                    continue
                
                student = students.get(student_name)
                course = courses.get(course_name)
                
                if not student or not course:
                    logger.warning(f"⚠️ Skipping row {idx}: missing student or course")
                    continue
                
                # Create feedback
                feedback = Feedback(
                    student_id=student.student_id,
                    course_id=course.course_id,
                    comment=str(comment)[:2000],
                    feedback_date=datetime.now() - timedelta(days=random.randint(0, 60))
                )
                session.add(feedback)
                session.flush()
                
                # Add sentiment if available
                if 'Sentiment' in row:
                    sentiment_label = str(row['Sentiment']).lower()
                    if sentiment_label not in ['positive', 'negative', 'neutral']:
                        sentiment_label = 'neutral'
                    
                    sentiment = Sentiment(
                        feedback_id=feedback.feedback_id,
                        sentiment_label=sentiment_label,
                        confidence=random.uniform(0.7, 0.95)
                    )
                    session.add(sentiment)
                
                feedback_count += 1
                
                if (idx + 1) % 10 == 0:
                    logger.info(f"  ✓ Processed {idx + 1} rows...")
                    session.commit()
                
            except Exception as e:
                logger.warning(f"⚠️ Error processing row {idx}: {e}")
                session.rollback()
                continue
        
        session.commit()
        session.close()
        
        logger.info(f"\n✅ Data loaded successfully!")
        logger.info(f"   • {len(courses)} courses")
        logger.info(f"   • {len(students)} students")
        logger.info(f"   • {feedback_count} feedback entries")
        
        return feedback_count
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        session.rollback()
        return 0


if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("LOAD DATA FROM HUGGINGFACE API")
    logger.info("=" * 60)
    
    try:
        count = load_data_from_api()
        
        if count > 0:
            logger.info("\n✨ Success! Database is ready.")
            logger.info("Run: python -m streamlit run app_streamlit.py")
        else:
            logger.error("\n❌ No data loaded. Check your internet connection or dataset name.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("\n⚠️ Cancelled by user")
        sys.exit(0)
