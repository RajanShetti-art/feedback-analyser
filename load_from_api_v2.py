"""
load_from_api_v2.py

Load NLPC-UOM dataset from HuggingFace API.
Handles the actual API response structure with feedback and suggestions.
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

# ORM Models (simplified)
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
    source = Column(String(50), default='huggingface')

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
    aspect_category = Column(String(100))
    created_date = Column(DateTime, default=datetime.now)


def get_first_rows(dataset_name: str, split: str = "train", limit: int = 100) -> List[Dict]:
    """Download first N rows from HuggingFace dataset."""
    try:
        url = f"https://datasets-server.huggingface.co/first-rows?dataset={dataset_name}&config=default&split={split}"
        logger.info(f"📡 Downloading data from {dataset_name}/{split}...")
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        rows = data.get('rows', [])
        
        logger.info(f"✓ Downloaded {len(rows)} row objects")
        return rows[:limit]
        
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Error downloading data: {e}")
        return []


def load_data_from_api():
    """Load data from HuggingFace API and populate database."""
    dataset_name = "NLPC-UOM/Student_feedback_analysis_dataset"
    
    # Download rows
    logger.info("\n" + "="*60)
    logger.info("LOAD DATA FROM HUGGINGFACE API")
    logger.info("="*60)
    
    api_rows = get_first_rows(dataset_name, split="train", limit=100)
    
    if not api_rows:
        logger.error("❌ No data downloaded")
        return 0
    
    session = SessionLocal()
    feedback_count = 0
    
    try:
        # Create default course
        logger.info("📚 Creating course...")
        course = Course(
            course_code="OOSD101",
            course_name="Object-Oriented Software Design",
            instructor_name="University Faculty",
            semester="Fall",
            academic_year="2024"
        )
        session.add(course)
        session.flush()
        course_id = course.course_id
        
        logger.info("👥 Creating students...")
        
        # Process each row from API
        logger.info("💬 Processing feedback from API...")
        
        for idx, api_row in enumerate(api_rows):
            try:
                row_data = api_row.get('row', {})
                
                if not row_data:
                    continue
                
                # Extract data from the complex structure
                # The structure has feedback as keys and suggestions as values
                entries = list(row_data.items())
                
                if not entries:
                    continue
                
                # Get the student ID from the first key (usually a number)
                student_id_str = None
                feedback_text = None
                suggestion_text = None
                
                # Parse the row structure
                for key, value in entries:
                    if isinstance(key, str):
                        if key.isdigit():
                            student_id_str = key
                        elif isinstance(value, str) and len(key) > 20:
                            # Long string is likely the feedback
                            feedback_text = key[:1000]  # Limit length
                            suggestion_text = str(value)[:1000] if value else None
                            break
                
                if not feedback_text:
                    continue
                
                # Create or get student
                student_code = f"STU{idx:04d}"
                student = Student(
                    student_code=student_code,
                    name=f"Student {idx+1}",
                    email=f"{student_code}@university.edu",
                    is_active=True
                )
                session.add(student)
                session.flush()
                
                # Create feedback
                feedback = Feedback(
                    student_id=student.student_id,
                    course_id=course_id,
                    comment=feedback_text,
                    feedback_date=datetime.now() - timedelta(days=random.randint(0, 60)),
                    source='huggingface'
                )
                session.add(feedback)
                session.flush()
                
                # Determine sentiment (simple heuristic)
                positive_words = ['good', 'great', 'excellent', 'best', 'helpful', 'easy', 'clear']
                negative_words = ['bad', 'poor', 'difficult', 'hard', 'confusing', 'worst', 'problem']
                
                text_lower = feedback_text.lower()
                sentiment_label = 'neutral'
                confidence = 0.6
                
                if any(word in text_lower for word in positive_words):
                    sentiment_label = 'positive'
                    confidence = 0.8
                elif any(word in text_lower for word in negative_words):
                    sentiment_label = 'negative'
                    confidence = 0.75
                
                # Add sentiment
                sentiment = Sentiment(
                    feedback_id=feedback.feedback_id,
                    sentiment_label=sentiment_label,
                    confidence=confidence
                )
                session.add(sentiment)
                
                # Add aspect if suggestion exists
                if suggestion_text:
                    aspect = Aspect(
                        feedback_id=feedback.feedback_id,
                        aspect_name="Project Duration",
                        sentiment=sentiment_label,
                        suggestion=suggestion_text,
                        aspect_category="Curriculum"
                    )
                    session.add(aspect)
                
                feedback_count += 1
                
                if (idx + 1) % 10 == 0:
                    logger.info(f"  ✓ Processed {idx + 1} rows...")
                    session.commit()
                
            except Exception as e:
                logger.warning(f"⚠️ Error processing row {idx}: {str(e)[:50]}")
                session.rollback()
                continue
        
        session.commit()
        session.close()
        
        logger.info(f"\n✅ Data loaded successfully!")
        logger.info(f"   • 1 course (OOSD)")
        logger.info(f"   • {feedback_count} students")
        logger.info(f"   • {feedback_count} feedback entries")
        
        return feedback_count
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        session.rollback()
        return 0


if __name__ == '__main__':
    try:
        count = load_data_from_api()
        
        if count > 0:
            logger.info("\n✨ Success! Database is ready.")
            logger.info("Run: python -m streamlit run app_streamlit.py")
        else:
            logger.warning("\n⚠️ Limited data loaded")
            
    except KeyboardInterrupt:
        logger.info("\n⚠️ Cancelled by user")
        sys.exit(0)
