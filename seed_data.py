"""
seed_data.py

Seed SQLite database with sample student feedback data for testing.
"""

import logging
from datetime import datetime, timedelta
import random
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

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

# Sample data
COURSES = [
    ('CSC101', 'Database Systems', 'Dr. Smith', 'Fall', '2024'),
    ('CSC102', 'Web Development', 'Dr. Johnson', 'Fall', '2024'),
    ('CSC103', 'Machine Learning', 'Dr. Williams', 'Spring', '2025'),
    ('CSC104', 'Data Structures', 'Dr. Brown', 'Fall', '2024'),
]

STUDENTS = [
    ('STU001', 'Alice Johnson'),
    ('STU002', 'Bob Smith'),
    ('STU003', 'Carol White'),
    ('STU004', 'David Lee'),
    ('STU005', 'Emma Davis'),
]

POSITIVE_FEEDBACK = [
    "Great course! Learned a lot.",
    "Excellent instructor, very clear explanations.",
    "The course was well organized and engaging.",
    "Loved the practical projects!",
    "One of the best courses I've taken.",
]

NEGATIVE_FEEDBACK = [
    "Too much material, not enough time.",
    "Assignments were confusing.",
    "Could improve the course materials.",
    "Pacing was too fast.",
    "Need more examples and exercises.",
]

NEUTRAL_FEEDBACK = [
    "Course was okay, average content.",
    "Some good parts, some could be better.",
    "Met my expectations.",
    "Nothing special but informative.",
    "Standard course delivery.",
]

def seed_database():
    """Seed database with sample data."""
    session = SessionLocal()
    
    try:
        # Clear existing data
        session.query(Aspect).delete()
        session.query(Sentiment).delete()
        session.query(Feedback).delete()
        session.query(Student).delete()
        session.query(Course).delete()
        session.commit()
        
        logger.info("📚 Creating courses...")
        courses = []
        for code, name, instructor, semester, year in COURSES:
            course = Course(
                course_code=code,
                course_name=name,
                instructor_name=instructor,
                semester=semester,
                academic_year=year
            )
            session.add(course)
            courses.append(course)
        session.commit()
        
        logger.info("👥 Creating students...")
        students = []
        for code, name in STUDENTS:
            student = Student(
                student_code=code,
                name=name,
                email=f"{code}@university.edu",
                is_active=True
            )
            session.add(student)
            students.append(student)
        session.commit()
        
        logger.info("💬 Creating feedback...")
        feedback_count = 0
        
        for student in students:
            for course in courses:
                # Create 2-3 feedback entries per student per course
                for _ in range(random.randint(1, 3)):
                    sentiment_type = random.choice(['positive', 'negative', 'neutral'])
                    
                    if sentiment_type == 'positive':
                        comment = random.choice(POSITIVE_FEEDBACK)
                        sentiment_label = 'positive'
                        confidence = random.uniform(0.8, 0.99)
                    elif sentiment_type == 'negative':
                        comment = random.choice(NEGATIVE_FEEDBACK)
                        sentiment_label = 'negative'
                        confidence = random.uniform(0.75, 0.95)
                    else:
                        comment = random.choice(NEUTRAL_FEEDBACK)
                        sentiment_label = 'neutral'
                        confidence = random.uniform(0.6, 0.8)
                    
                    # Create feedback
                    feedback = Feedback(
                        student_id=student.student_id,
                        course_id=course.course_id,
                        comment=comment,
                        feedback_date=datetime.utcnow() - timedelta(days=random.randint(0, 30))
                    )
                    session.add(feedback)
                    session.flush()
                    
                    # Create sentiment
                    sentiment = Sentiment(
                        feedback_id=feedback.feedback_id,
                        sentiment_label=sentiment_label,
                        confidence=confidence
                    )
                    session.add(sentiment)
                    feedback_count += 1
        
        session.commit()
        logger.info(f"✅ Database seeded successfully!")
        logger.info(f"   • {len(courses)} courses created")
        logger.info(f"   • {len(students)} students created")
        logger.info(f"   • {feedback_count} feedback entries created")
        
    except Exception as e:
        logger.error(f"❌ Error seeding database: {e}")
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("SEEDING DATABASE")
    logger.info("=" * 60)
    seed_database()
    logger.info("\n✨ Ready to go!")
    logger.info("Run: python -m streamlit run app_streamlit.py")
