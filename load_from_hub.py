"""
load_from_hub.py

Load student feedback data directly from HuggingFace Hub TSV files.
"""

import os
import sys
import logging
from datetime import datetime, timedelta
import random

import pandas as pd
from huggingface_hub import hf_hub_download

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


def load_data_from_hub():
    """Load data from HuggingFace Hub."""
    repo_id = "NLPC-UOM/Student_feedback_analysis_dataset"
    
    # List of TSV files to try
    file_paths = [
        "Annotated Student Feedback Data/Annotator_1/towe-eacl_recreation_data_set/defomative comment removed/train.tsv",
        "Annotated Student Feedback Data/Annotator_1/towe-eacl_recreation_data_set/less than 100 lengthy comment/train.tsv"
    ]
    
    logger.info("\n" + "="*70)
    logger.info("LOAD DATA FROM HUGGINGFACE HUB")
    logger.info("="*70)
    
    dataframes = []
    
    # Try to load each file
    for file_path in file_paths:
        df = load_tsv_file(repo_id, file_path)
        if df is not None:
            dataframes.append(df)
    
    if not dataframes:
        logger.error("❌ Could not load any data files")
        return 0
    
    # Normalize dataframes to consistent column count
    logger.info("\n📋 Normalizing data...")
    normalized_dfs = []
    
    for i, df in enumerate(dataframes):
        if len(df.columns) >= 3:
            new_df = df.iloc[:, 0:3].copy()
            new_df.columns = ['id', 'feedback_text', 'annotation']
            normalized_dfs.append(new_df)
            logger.info(f"  ✓ Normalized dataframe {i} ({len(new_df)} rows)")
        else:
            logger.warning(f"  ⚠️ Skipping dataframe {i} with only {len(df.columns)} columns")
    
    if not normalized_dfs:
        logger.error("❌ No valid dataframes after normalization")
        return 0
    
    # Combine dataframes
    combined_df = pd.concat(normalized_dfs, ignore_index=True)
    logger.info(f"\n✓ Combined {len(combined_df)} total rows")
    
    # Insert into database
    logger.info("\n" + "="*70)
    logger.info("INSERT INTO DATABASE")
    logger.info("="*70)
    
    session = SessionLocal()
    feedback_count = 0
    
    try:
        # Create course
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
        
        logger.info("👥 Creating students and feedback...")
        
        # Process each row
        for idx, row in combined_df.iterrows():
            try:
                feedback_text = str(row['feedback_text']).strip()
                annotation = str(row['annotation']).strip()
                
                if not feedback_text or len(feedback_text) < 5:
                    continue
                
                # Create student
                student_code = f"STU{idx:05d}"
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
                
                # Determine sentiment
                positive_words = ['good', 'great', 'excellent', 'best', 'helpful', 'easy', 'clear', 'well', 'effective']
                negative_words = ['bad', 'poor', 'difficult', 'hard', 'confusing', 'worst', 'problem', 'issue', 'weak']
                
                text_lower = feedback_text.lower()
                sentiment_label = 'neutral'
                confidence = 0.6
                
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
                        aspect_category="Curriculum"
                    )
                    session.add(aspect)
                
                feedback_count += 1
                
                if (idx + 1) % 50 == 0:
                    logger.info(f"  ✓ Processed {idx + 1} rows...")
                    session.commit()
                
            except Exception as e:
                logger.warning(f"⚠️ Error processing row {idx}: {str(e)[:50]}")
                session.rollback()
                continue
        
        session.commit()
        session.close()
        
        logger.info(f"\n✅ Successfully loaded {feedback_count} feedback entries!")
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
        count = load_data_from_hub()
        
        if count > 0:
            logger.info("\n✨ Success! Database ready for Streamlit.")
            logger.info("Run: python -m streamlit run app_streamlit.py")
        else:
            logger.error("\n❌ No data loaded")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("\n⚠️ Cancelled by user")
        sys.exit(0)
