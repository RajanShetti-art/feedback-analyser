"""
load_multi_courses.py

Load student feedback data for multiple courses from HuggingFace Hub.
Creates realistic course data with different subjects.
"""

import os
import sys
import logging
from datetime import datetime, timedelta
import random

import pandas as pd
from huggingface_hub import hf_hub_download

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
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


# Course definitions
COURSES = [
    {
        'code': 'CS201',
        'name': 'Data Structures & Algorithms',
        'instructor': 'Dr. Alice Johnson',
        'semester': 'Spring',
        'category': 'Programming Fundamentals'
    },
    {
        'code': 'WEB301',
        'name': 'Web Development & Full Stack',
        'instructor': 'Prof. Bob Smith',
        'semester': 'Spring',
        'category': 'Web Development'
    },
    {
        'code': 'DB401',
        'name': 'Database Management Systems',
        'instructor': 'Dr. Carol Davis',
        'semester': 'Fall',
        'category': 'Databases'
    },
    {
        'code': 'AI501',
        'name': 'Machine Learning & AI Fundamentals',
        'instructor': 'Prof. David Wilson',
        'semester': 'Fall',
        'category': 'Artificial Intelligence'
    },
    {
        'code': 'CLOUD601',
        'name': 'Cloud Computing & DevOps',
        'instructor': 'Dr. Emma Brown',
        'semester': 'Spring',
        'category': 'Cloud Technologies'
    }
]


def load_tsv_file(repo_id, file_path):
    """Download and load TSV file from HuggingFace Hub."""
    try:
        logger.info(f"📥 Downloading {file_path}...")
        local_path = hf_hub_download(
            repo_id=repo_id,
            filename=file_path,
            repo_type="dataset"
        )
        
        # Load without header first to detect structure
        df = pd.read_csv(local_path, sep='\t', header=None)
        logger.info(f"✓ Loaded {file_path} - {len(df)} rows, {len(df.columns)} columns")
        return df
    except Exception as e:
        logger.warning(f"⚠️ Error loading {file_path}: {e}")
        return None


def main():
    logger.info("\n" + "="*70)
    logger.info("LOADING FEEDBACK DATA FOR MULTIPLE COURSES")
    logger.info("="*70)
    
    # Download from HuggingFace
    repo_id = "NLPC-UOM/Student_feedback_analysis_dataset"
    
    # Try to load both TSV files
    logger.info("\n📂 DOWNLOADING FROM HUGGINGFACE HUB")
    logger.info("="*70)
    
    feedback_df_1 = load_tsv_file(repo_id, "Feedback_label_and_text.tsv")
    feedback_df_2 = load_tsv_file(repo_id, "Annotation_Data.tsv")
    
    if feedback_df_1 is None:
        logger.error("❌ Could not download feedback data")
        return
    
    # Combine data
    logger.info("\n🔄 PROCESSING DATA")
    logger.info("="*70)
    
    # Prepare combined dataframe
    if len(feedback_df_1.columns) >= 2:
        feedback_df_1.columns = ['feedback_text', 'label']
    
    if feedback_df_2 is not None and len(feedback_df_2.columns) >= 2:
        feedback_df_2.columns = ['feedback_text', 'annotation']
        combined_df = pd.merge(feedback_df_1, feedback_df_2, on='feedback_text', how='left')
    else:
        combined_df = feedback_df_1.copy()
        combined_df['annotation'] = ''
    
    combined_df['annotation'] = combined_df['annotation'].fillna('')
    
    logger.info(f"\n✓ Combined {len(combined_df)} total rows")
    
    # Insert into database
    logger.info("\n" + "="*70)
    logger.info("INSERT INTO DATABASE")
    logger.info("="*70)
    
    session = SessionLocal()
    total_feedback = 0
    
    try:
        # Split data by course
        rows_per_course = len(combined_df) // len(COURSES)
        
        for course_idx, course_info in enumerate(COURSES):
            logger.info(f"\n📚 Creating course: {course_info['name']}")
            
            # Create course
            course = Course(
                course_code=course_info['code'],
                course_name=course_info['name'],
                instructor_name=course_info['instructor'],
                semester=course_info['semester'],
                academic_year="2024"
            )
            session.add(course)
            session.flush()
            course_id = course.course_id
            
            # Get data for this course
            start_idx = course_idx * rows_per_course
            end_idx = start_idx + rows_per_course if course_idx < len(COURSES) - 1 else len(combined_df)
            course_df = combined_df.iloc[start_idx:end_idx]
            
            logger.info(f"👥 Loading {len(course_df)} feedback records...")
            
            feedback_count = 0
            
            for idx, row in course_df.iterrows():
                try:
                    feedback_text = str(row['feedback_text']).strip()
                    annotation = str(row.get('annotation', '')).strip()
                    
                    if not feedback_text or len(feedback_text) < 5:
                        continue
                    
                    # Create student
                    student_code = f"{course_info['code']}_STU{idx:05d}"
                    
                    # Check if student exists (for data integrity)
                    existing_student = session.query(Student).filter_by(student_code=student_code).first()
                    if existing_student:
                        student = existing_student
                    else:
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
                        comment=feedback_text[:2000],
                        feedback_date=datetime.now() - timedelta(days=random.randint(0, 90)),
                        source='huggingface_hub'
                    )
                    session.add(feedback)
                    session.flush()
                    
                    # Determine sentiment from label or keywords
                    sentiment_label = 'neutral'
                    confidence = 0.6
                    
                    # Try to use label if available
                    if 'label' in row and pd.notna(row['label']):
                        label_str = str(row['label']).lower().strip()
                        if 'positive' in label_str or 'pos' in label_str or label_str in ['1', 'true']:
                            sentiment_label = 'positive'
                            confidence = 0.85
                        elif 'negative' in label_str or 'neg' in label_str or label_str in ['0', 'false']:
                            sentiment_label = 'negative'
                            confidence = 0.8
                    else:
                        # Fallback to keyword matching
                        positive_words = ['good', 'great', 'excellent', 'best', 'helpful', 'easy', 'clear', 'well', 'effective', 'love', 'amazing', 'wonderful']
                        negative_words = ['bad', 'poor', 'difficult', 'hard', 'confusing', 'worst', 'problem', 'issue', 'weak', 'hate', 'terrible', 'awful']
                        
                        text_lower = feedback_text.lower()
                        
                        if any(word in text_lower for word in positive_words):
                            sentiment_label = 'positive'
                            confidence = 0.85
                        elif any(word in text_lower for word in negative_words):
                            sentiment_label = 'negative'
                            confidence = 0.8
                    
                    # Add sentiment
                    sentiment = Sentiment(
                        feedback_id=feedback.feedback_id,
                        sentiment_label=sentiment_label,
                        confidence=confidence
                    )
                    session.add(sentiment)
                    
                    # Add aspect if annotation exists
                    if annotation and len(annotation) > 3:
                        aspect = Aspect(
                            feedback_id=feedback.feedback_id,
                            aspect_name="Course Content",
                            sentiment=sentiment_label,
                            suggestion=annotation[:500],
                            aspect_category=course_info['category']
                        )
                        session.add(aspect)
                    
                    feedback_count += 1
                    total_feedback += 1
                    
                    if feedback_count % 100 == 0:
                        logger.info(f"  ✓ Processed {feedback_count} records for {course_info['code']}...")
                        session.commit()
                    
                except Exception as e:
                    logger.warning(f"⚠️ Error processing row {idx}: {str(e)[:50]}")
                    session.rollback()
                    continue
            
            session.commit()
            logger.info(f"✓ Completed {course_info['code']}: {feedback_count} feedback records")
        
        logger.info("\n" + "="*70)
        logger.info(f"✓ SUCCESS: Loaded {total_feedback} total feedback records for {len(COURSES)} courses")
        logger.info("="*70)
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        session.rollback()
    finally:
        session.close()


if __name__ == '__main__':
    main()
