"""
generate_multi_courses.py

Generate feedback data for multiple courses from existing SQLite data.
Distributes existing feedback across different courses.
"""

import os
import logging
from datetime import datetime, timedelta
import random

from crud import SessionLocal, Course, Feedback, Sentiment, Student, Aspect
from sqlalchemy.exc import IntegrityError

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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
    },
    {
        'code': 'SEC701',
        'name': 'Cybersecurity & Information Security',
        'instructor': 'Prof. Frank Miller',
        'semester': 'Fall',
        'category': 'Security'
    }
]


def main():
    logger.info("\n" + "="*70)
    logger.info("GENERATING FEEDBACK DATA FOR MULTIPLE COURSES")
    logger.info("="*70)
    
    session = SessionLocal()
    
    try:
        # Check existing courses
        existing_courses = session.query(Course).all()
        existing_feedback = session.query(Feedback).all()
        
        logger.info(f"\n📊 Current state:")
        logger.info(f"  - Existing courses: {len(existing_courses)}")
        logger.info(f"  - Existing feedback: {len(existing_feedback)}")
        
        if not existing_feedback:
            logger.error("❌ No existing feedback found. Please load data first using load_from_hub.py")
            return
        
        # Create new courses
        logger.info(f"\n📚 Creating {len(COURSES)} courses...")
        course_map = {}
        
        for course_info in COURSES:
            try:
                # Check if course exists
                existing = session.query(Course).filter_by(course_code=course_info['code']).first()
                if existing:
                    logger.info(f"  ⚠️  Course {course_info['code']} already exists")
                    course_map[course_info['code']] = existing.course_id
                    continue
                
                course = Course(
                    course_code=course_info['code'],
                    course_name=course_info['name'],
                    instructor_name=course_info['instructor'],
                    semester=course_info['semester'],
                    academic_year="2024"
                )
                session.add(course)
                session.flush()
                course_map[course_info['code']] = course.course_id
                logger.info(f"  ✓ Created {course_info['code']}")
            except IntegrityError:
                session.rollback()
                existing = session.query(Course).filter_by(course_code=course_info['code']).first()
                course_map[course_info['code']] = existing.course_id
                logger.info(f"  ⚠️  Course {course_info['code']} already exists")
            except Exception as e:
                logger.error(f"  ✗ Error creating course {course_info['code']}: {e}")
                session.rollback()
                continue
        
        session.commit()
        
        # Distribute existing feedback to new courses
        logger.info(f"\n🔄 Distributing feedback to courses...")
        
        course_list = list(COURSES)
        all_feedback = session.query(Feedback).all()
        course_idx = 0
        
        for idx, feedback in enumerate(all_feedback):
            try:
                # Cycle through courses
                current_course = course_list[course_idx % len(course_list)]
                new_course_id = course_map[current_course['code']]
                
                # Update feedback course_id
                feedback.course_id = new_course_id
                
                # Create new student for this course
                student_code = f"{current_course['code']}_STU{idx:05d}"
                
                # Check if student exists
                existing_student = session.query(Student).filter_by(student_code=student_code).first()
                if not existing_student:
                    student = Student(
                        student_code=student_code,
                        name=f"Student {idx+1}",
                        email=f"{student_code}@university.edu",
                        is_active=True
                    )
                    session.add(student)
                    session.flush()
                    feedback.student_id = student.student_id
                
                course_idx += 1
                
                if (idx + 1) % 500 == 0:
                    logger.info(f"  ✓ Processed {idx + 1}/{len(all_feedback)} feedback records...")
                    session.commit()
                
            except Exception as e:
                logger.warning(f"  ⚠️  Error processing feedback {feedback.feedback_id}: {str(e)[:50]}")
                session.rollback()
                continue
        
        session.commit()
        
        # Log summary
        logger.info(f"\n" + "="*70)
        logger.info("SUMMARY")
        logger.info("="*70)
        
        for course_info in COURSES:
            course_id = course_map[course_info['code']]
            feedback_count = session.query(Feedback).filter_by(course_id=course_id).count()
            logger.info(f"  {course_info['code']:10} - {feedback_count:5} feedback records")
        
        total_feedback = session.query(Feedback).count()
        total_courses = session.query(Course).count()
        
        logger.info(f"\n✓ SUCCESS:")
        logger.info(f"  - Total courses: {total_courses}")
        logger.info(f"  - Total feedback records: {total_feedback}")
        logger.info("="*70)
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        session.rollback()
    finally:
        session.close()


if __name__ == '__main__':
    main()
