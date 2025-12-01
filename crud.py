"""
crud.py

Safe CRUD operations using SQLAlchemy.
- All operations validate IDs and return clear success/error messages
- Manages feedback, sentiment, and aspect records
- Provides analytics and trend queries
- Automatic issue detection for high-risk courses
- Single write layer for the entire application
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple, Any

from sqlalchemy import create_engine, func, and_, or_, desc, case, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")

# SQLAlchemy setup
try:
    engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
    # Test connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    SessionLocal = sessionmaker(bind=engine)
    DATABASE_CONNECTED = True
except Exception as e:
    logger.warning(f"⚠️ Database not available: {e}")
    # Create a dummy engine for demo mode
    engine = None
    SessionLocal = None
    DATABASE_CONNECTED = False

Base = declarative_base()


# ============================================================================
# ORM Models (reflected from existing tables)
# ============================================================================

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
    student_id = Column(Integer, ForeignKey('student.student_id', ondelete='SET NULL'))
    course_id = Column(Integer, ForeignKey('course.course_id', ondelete='SET NULL'))
    comment = Column(Text)
    feedback_date = Column(DateTime, default=datetime.utcnow)
    source = Column(String(50), default='dataset')
    created_at = Column(DateTime)
    updated_at = Column(DateTime)


class Sentiment(Base):
    __tablename__ = 'sentiment'
    
    sentiment_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id', ondelete='CASCADE'), unique=True)
    sentiment_label = Column(String(50))
    confidence = Column(Float, default=0.5)
    created_date = Column(DateTime)


class Aspect(Base):
    __tablename__ = 'aspect'
    
    aspect_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer, ForeignKey('feedback.feedback_id', ondelete='CASCADE'))
    aspect_name = Column(String(100))
    sentiment = Column(String(50))
    suggestion = Column(Text)
    aspect_category = Column(String(100))
    created_date = Column(DateTime)


class FeedbackAudit(Base):
    __tablename__ = 'feedback_audit'
    
    audit_id = Column(Integer, primary_key=True)
    feedback_id = Column(Integer)
    action = Column(String(50))
    old_comment = Column(Text)
    new_comment = Column(Text)
    changed_by = Column(String(255), default='system')
    changed_at = Column(DateTime, default=datetime.utcnow)


class Issue(Base):
    __tablename__ = 'issue'
    
    issue_id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey('course.course_id', ondelete='CASCADE'))
    issue_type = Column(String(50))
    severity = Column(String(20), default='medium')
    description = Column(Text)
    negative_percentage = Column(Float)
    total_feedback_count = Column(Integer)
    trigger_date = Column(DateTime, default=datetime.utcnow)
    resolved = Column(Boolean, default=False)
    resolved_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================================================
# CRUD Operations Class
# ============================================================================

class FeedbackCRUD:
    """Safe CRUD operations for feedback system."""
    
    def __init__(self):
        self.session = SessionLocal()
    
    def close(self):
        """Close database session."""
        if self.session:
            self.session.close()
    
    # ========================================================================
    # FEEDBACK OPERATIONS
    # ========================================================================
    
    def insert_feedback(self, student_id: int, course_id: int, comment: str, 
                       source: str = 'manual') -> Dict[str, Any]:
        """Insert new feedback record.
        
        Returns:
            {'success': bool, 'feedback_id': int or None, 'message': str}
        """
        try:
            # Validate IDs
            student = self.session.query(Student).filter_by(student_id=student_id).first()
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            
            if not student:
                return {'success': False, 'feedback_id': None, 
                       'message': f'Student ID {student_id} not found'}
            if not course:
                return {'success': False, 'feedback_id': None,
                       'message': f'Course ID {course_id} not found'}
            
            if not comment or len(comment.strip()) < 5:
                return {'success': False, 'feedback_id': None,
                       'message': 'Comment must be at least 5 characters'}
            
            # Create feedback
            feedback = Feedback(
                student_id=student_id,
                course_id=course_id,
                comment=comment.strip(),
                source=source,
                feedback_date=datetime.utcnow()
            )
            
            self.session.add(feedback)
            self.session.flush()
            feedback_id = feedback.feedback_id
            
            # Audit log
            audit = FeedbackAudit(
                feedback_id=feedback_id,
                action='INSERT',
                new_comment=comment,
                changed_by='manual'
            )
            self.session.add(audit)
            self.session.commit()
            
            logger.info(f"✓ Inserted feedback {feedback_id}")
            return {'success': True, 'feedback_id': feedback_id,
                   'message': f'Feedback {feedback_id} inserted successfully'}
            
        except SQLAlchemyError as e:
            self.session.rollback()
            logger.error(f"✗ Insert feedback failed: {str(e)}")
            return {'success': False, 'feedback_id': None,
                   'message': f'Database error: {str(e)}'}
    
    def update_feedback(self, feedback_id: int, new_comment: str) -> Dict[str, Any]:
        """Update existing feedback record.
        
        Returns:
            {'success': bool, 'message': str}
        """
        try:
            feedback = self.session.query(Feedback).filter_by(feedback_id=feedback_id).first()
            
            if not feedback:
                return {'success': False, 
                       'message': f'Feedback ID {feedback_id} not found'}
            
            if not new_comment or len(new_comment.strip()) < 5:
                return {'success': False,
                       'message': 'Comment must be at least 5 characters'}
            
            old_comment = feedback.comment
            feedback.comment = new_comment.strip()
            feedback.updated_at = datetime.utcnow()
            
            # Audit log
            audit = FeedbackAudit(
                feedback_id=feedback_id,
                action='UPDATE',
                old_comment=old_comment,
                new_comment=new_comment,
                changed_by='manual'
            )
            self.session.add(audit)
            self.session.commit()
            
            logger.info(f"✓ Updated feedback {feedback_id}")
            return {'success': True,
                   'message': f'Feedback {feedback_id} updated successfully'}
            
        except SQLAlchemyError as e:
            self.session.rollback()
            logger.error(f"✗ Update feedback failed: {str(e)}")
            return {'success': False,
                   'message': f'Database error: {str(e)}'}
    
    def delete_feedback(self, feedback_id: int) -> Dict[str, Any]:
        """Delete feedback record (with audit trail).
        
        Returns:
            {'success': bool, 'message': str}
        """
        try:
            feedback = self.session.query(Feedback).filter_by(feedback_id=feedback_id).first()
            
            if not feedback:
                return {'success': False,
                       'message': f'Feedback ID {feedback_id} not found'}
            
            old_comment = feedback.comment
            
            # Audit log before deletion
            audit = FeedbackAudit(
                feedback_id=feedback_id,
                action='DELETE',
                old_comment=old_comment,
                changed_by='manual'
            )
            self.session.add(audit)
            
            # Delete (cascade will handle sentiment and aspects)
            self.session.delete(feedback)
            self.session.commit()
            
            logger.info(f"✓ Deleted feedback {feedback_id}")
            return {'success': True,
                   'message': f'Feedback {feedback_id} deleted successfully (audit logged)'}
            
        except SQLAlchemyError as e:
            self.session.rollback()
            logger.error(f"✗ Delete feedback failed: {str(e)}")
            return {'success': False,
                   'message': f'Database error: {str(e)}'}
    
    # ========================================================================
    # RETRIEVAL OPERATIONS
    # ========================================================================
    
    def get_feedback_by_course(self, course_id: int, limit: int = 100) -> Dict[str, Any]:
        """Get feedback for a course.
        
        Returns:
            {'success': bool, 'data': List[Dict], 'count': int, 'message': str}
        """
        try:
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            if not course:
                return {'success': False, 'data': [], 'count': 0,
                       'message': f'Course ID {course_id} not found'}
            
            feedbacks = self.session.query(Feedback)\
                .filter_by(course_id=course_id)\
                .order_by(desc(Feedback.feedback_date))\
                .limit(limit)\
                .all()
            
            data = [{
                'feedback_id': f.feedback_id,
                'comment': f.comment,
                'feedback_date': f.feedback_date.isoformat() if f.feedback_date else None,
                'source': f.source
            } for f in feedbacks]
            
            return {'success': True, 'data': data, 'count': len(data),
                   'message': f'Retrieved {len(data)} feedback records'}
            
        except SQLAlchemyError as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': [], 'count': 0,
                   'message': f'Database error: {str(e)}'}
    
    # ========================================================================
    # ANALYTICS OPERATIONS
    # ========================================================================
    
    def get_aspect_counts(self, course_id: int) -> Dict[str, Any]:
        """Get aspect category counts for a course.
        
        Returns:
            {'success': bool, 'data': Dict[str, int], 'message': str}
        """
        try:
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            if not course:
                return {'success': False, 'data': {},
                       'message': f'Course ID {course_id} not found'}
            
            # Get feedbacks for this course
            feedback_ids = self.session.query(Feedback.feedback_id)\
                .filter_by(course_id=course_id).all()
            feedback_ids = [f[0] for f in feedback_ids]
            
            if not feedback_ids:
                return {'success': True, 'data': {},
                       'message': 'No feedback for this course'}
            
            # Count aspects by category
            aspects = self.session.query(
                Aspect.aspect_category,
                func.count(Aspect.aspect_id).label('count')
            ).filter(Aspect.feedback_id.in_(feedback_ids))\
             .group_by(Aspect.aspect_category).all()
            
            data = {aspect[0] or 'Unknown': aspect[1] for aspect in aspects}
            
            return {'success': True, 'data': data,
                   'message': f'Retrieved aspect counts for course {course_id}'}
            
        except SQLAlchemyError as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': {},
                   'message': f'Database error: {str(e)}'}
    
    def sentiment_summary(self, course_id: int) -> Dict[str, Any]:
        """Get sentiment summary for a course.
        
        Returns:
            {'success': bool, 'data': {'positive': int, 'negative': int, 'neutral': int}, 'message': str}
        """
        try:
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            if not course:
                return {'success': False, 'data': {},
                       'message': f'Course ID {course_id} not found'}
            
            # Get feedbacks for this course
            feedback_ids = self.session.query(Feedback.feedback_id)\
                .filter_by(course_id=course_id).all()
            feedback_ids = [f[0] for f in feedback_ids]
            
            if not feedback_ids:
                return {'success': True, 'data': {'positive': 0, 'negative': 0, 'neutral': 0},
                       'message': 'No feedback for this course'}
            
            # Count sentiments
            sentiments = self.session.query(
                Sentiment.sentiment_label,
                func.count(Sentiment.sentiment_id).label('count')
            ).filter(Sentiment.feedback_id.in_(feedback_ids))\
             .group_by(Sentiment.sentiment_label).all()
            
            data = {
                'positive': 0,
                'negative': 0,
                'neutral': 0
            }
            
            for label, count in sentiments:
                if label and label.lower() in data:
                    data[label.lower()] = count
            
            return {'success': True, 'data': data,
                   'message': f'Retrieved sentiment summary for course {course_id}'}
            
        except SQLAlchemyError as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': {},
                   'message': f'Database error: {str(e)}'}
    
    def sentiment_trend(self, course_id: int, days: int = 30) -> Dict[str, Any]:
        """Get sentiment trend over time for a course.
        
        Returns:
            {'success': bool, 'data': List[{date: str, positive: int, negative: int, neutral: int}], 'message': str}
        """
        try:
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            if not course:
                return {'success': False, 'data': [],
                       'message': f'Course ID {course_id} not found'}
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Query sentiment trends
            trends = self.session.query(
                func.date(Feedback.feedback_date).label('date'),
                Sentiment.sentiment_label,
                func.count(Sentiment.sentiment_id).label('count')
            ).join(Feedback, Sentiment.feedback_id == Feedback.feedback_id)\
             .filter(Feedback.course_id == course_id)\
             .filter(Feedback.feedback_date >= cutoff_date)\
             .group_by(func.date(Feedback.feedback_date), Sentiment.sentiment_label)\
             .order_by(func.date(Feedback.feedback_date)).all()
            
            # Organize data
            trend_dict = {}
            for date, label, count in trends:
                date_str = str(date)
                if date_str not in trend_dict:
                    trend_dict[date_str] = {'positive': 0, 'negative': 0, 'neutral': 0}
                if label and label.lower() in trend_dict[date_str]:
                    trend_dict[date_str][label.lower()] = count
            
            data = [{'date': date, **counts} for date, counts in sorted(trend_dict.items())]
            
            return {'success': True, 'data': data,
                   'message': f'Retrieved sentiment trend for {days} days'}
            
        except SQLAlchemyError as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': [],
                   'message': f'Database error: {str(e)}'}
    
    def find_high_risk_courses(self, threshold: float = 0.25, days: int = 14) -> Dict[str, Any]:
        """Find courses with high negative feedback percentage.
        
        Returns:
            {'success': bool, 'data': List[{course_id, course_name, negative_percentage}], 'message': str}
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get all courses with feedback in the period
            courses_with_feedback = self.session.query(
                Course.course_id,
                Course.course_name,
                func.count(Feedback.feedback_id).label('total_feedback'),
                func.sum(case(
                    (Sentiment.sentiment_label == 'negative', 1),
                    else_=0
                )).label('negative_count')
            ).join(Feedback, Course.course_id == Feedback.course_id)\
             .join(Sentiment, Feedback.feedback_id == Sentiment.feedback_id)\
             .filter(Feedback.feedback_date >= cutoff_date)\
             .group_by(Course.course_id, Course.course_name).all()
            
            high_risk = []
            for course_id, course_name, total, neg_count in courses_with_feedback:
                if total and total > 0:
                    neg_pct = (neg_count or 0) / total
                    if neg_pct >= threshold:
                        high_risk.append({
                            'course_id': course_id,
                            'course_name': course_name,
                            'negative_percentage': round(neg_pct * 100, 2),
                            'total_feedback': total,
                            'negative_count': neg_count or 0
                        })
            
            # Sort by negative percentage descending
            high_risk.sort(key=lambda x: x['negative_percentage'], reverse=True)
            
            return {'success': True, 'data': high_risk,
                   'message': f'Found {len(high_risk)} courses with >{threshold*100}% negative feedback'}
            
        except Exception as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': [],
                   'message': f'Database error: {str(e)}'}
    
    def get_top_quotes(self, course_id: int, sentiment: str = 'positive', 
                      limit: int = 5) -> Dict[str, Any]:
        """Get top feedback quotes by sentiment.
        
        Returns:
            {'success': bool, 'data': List[str], 'message': str}
        """
        try:
            course = self.session.query(Course).filter_by(course_id=course_id).first()
            if not course:
                return {'success': False, 'data': [],
                       'message': f'Course ID {course_id} not found'}
            
            # Get top feedback for sentiment
            quotes = self.session.query(Feedback.comment)\
                .join(Sentiment, Feedback.feedback_id == Sentiment.feedback_id)\
                .filter(Feedback.course_id == course_id)\
                .filter(Sentiment.sentiment_label == sentiment)\
                .filter(Feedback.comment.isnot(None))\
                .order_by(desc(Feedback.feedback_date))\
                .limit(limit).all()
            
            data = [q[0] for q in quotes if q[0]]
            
            return {'success': True, 'data': data,
                   'message': f'Retrieved top {sentiment} quotes'}
            
        except SQLAlchemyError as e:
            logger.error(f"✗ Query failed: {str(e)}")
            return {'success': False, 'data': [],
                   'message': f'Database error: {str(e)}'}


# ============================================================================
# Convenience Functions
# ============================================================================

def get_crud_instance() -> FeedbackCRUD:
    """Get a CRUD instance."""
    if not DATABASE_CONNECTED:
        raise ConnectionError(
            "⚠️ Database not available. Please:\n"
            "1. Install and start PostgreSQL\n"
            "2. Update DATABASE_URL in .env with correct credentials\n"
            "3. Run: python db_check_and_patch.py\n"
            "4. Restart the app"
        )
    return FeedbackCRUD()


if __name__ == '__main__':
    # Test basic connectivity
    crud = get_crud_instance()
    print("✓ CRUD module loaded successfully")
    crud.close()
