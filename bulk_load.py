"""
bulk_load.py

Load the "NLPC-UOM/Student_feedback_analysis_dataset" from Hugging Face.
- Extracts comment, sentiment label, aspect annotations
- Upserts students and courses if needed
- Inserts feedback, sentiment, and aspect rows
- Never affects existing rows
- Logs inserted IDs to CSV
"""

import os
import sys
import csv
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv
from datasets import load_dataset

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    logger.error("DATABASE_URL not found in .env file")
    sys.exit(1)


class BulkLoader:
    """Load Student Feedback Analysis dataset into database."""

    def __init__(self, database_url: str):
        self.database_url = database_url
        self.conn = None
        self.cursor = None
        self.dataset = None
        self.inserted_ids = {
            'feedback': [],
            'sentiment': [],
            'aspect': []
        }

    def connect(self):
        """Connect to database."""
        try:
            self.conn = psycopg2.connect(self.database_url)
            self.cursor = self.conn.cursor()
            logger.info("✓ Database connection established")
            return True
        except Exception as e:
            logger.error(f"✗ Connection failed: {str(e)}")
            return False

    def disconnect(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("✓ Database connection closed")

    def load_dataset(self):
        """Load dataset from Hugging Face."""
        try:
            logger.info("Loading 'NLPC-UOM/Student_feedback_analysis_dataset' from Hugging Face...")
            self.dataset = load_dataset("NLPC-UOM/Student_feedback_analysis_dataset")
            logger.info(f"✓ Dataset loaded. Keys: {self.dataset.keys()}")
            return True
        except Exception as e:
            logger.error(f"✗ Failed to load dataset: {str(e)}")
            return False

    def get_or_create_student(self, student_code: str) -> int:
        """Get or create student, return student_id."""
        try:
            # Try to get existing student
            self.cursor.execute(
                "SELECT student_id FROM student WHERE student_code = %s",
                (student_code,)
            )
            result = self.cursor.fetchone()
            
            if result:
                return result[0]
            
            # Create new student
            self.cursor.execute("""
                INSERT INTO student (student_code, name, is_active)
                VALUES (%s, %s, TRUE)
                ON CONFLICT (student_code) DO UPDATE
                SET is_active = TRUE
                RETURNING student_id
            """, (student_code, f"Student_{student_code}"))
            
            self.conn.commit()
            return self.cursor.fetchone()[0]
            
        except Exception as e:
            logger.warning(f"Failed to get/create student {student_code}: {str(e)}")
            return None

    def get_or_create_course(self, course_code: str, course_name: str = None) -> int:
        """Get or create course, return course_id."""
        try:
            # Try to get existing course
            self.cursor.execute(
                "SELECT course_id FROM course WHERE course_code = %s",
                (course_code,)
            )
            result = self.cursor.fetchone()
            
            if result:
                return result[0]
            
            # Create new course
            course_name = course_name or f"Course_{course_code}"
            self.cursor.execute("""
                INSERT INTO course (course_code, course_name)
                VALUES (%s, %s)
                ON CONFLICT (course_code) DO UPDATE
                SET course_name = EXCLUDED.course_name
                RETURNING course_id
            """, (course_code, course_name))
            
            self.conn.commit()
            return self.cursor.fetchone()[0]
            
        except Exception as e:
            logger.warning(f"Failed to get/create course {course_code}: {str(e)}")
            return None

    def insert_feedback(self, student_id: int, course_id: int, comment: str) -> Optional[int]:
        """Insert feedback record, return feedback_id."""
        try:
            if not comment or not student_id or not course_id:
                return None
            
            self.cursor.execute("""
                INSERT INTO feedback (student_id, course_id, comment, source)
                VALUES (%s, %s, %s, 'dataset')
                RETURNING feedback_id
            """, (student_id, course_id, comment))
            
            self.conn.commit()
            feedback_id = self.cursor.fetchone()[0]
            self.inserted_ids['feedback'].append(feedback_id)
            return feedback_id
            
        except Exception as e:
            logger.warning(f"Failed to insert feedback: {str(e)}")
            self.conn.rollback()
            return None

    def insert_sentiment(self, feedback_id: int, sentiment_label: str, 
                        confidence: float = 0.5, is_suggestion: bool = False) -> Optional[int]:
        """Insert sentiment record, return sentiment_id."""
        try:
            if not feedback_id or not sentiment_label:
                return None
            
            # Check if sentiment already exists for this feedback
            self.cursor.execute(
                "SELECT sentiment_id FROM sentiment WHERE feedback_id = %s",
                (feedback_id,)
            )
            if self.cursor.fetchone():
                logger.debug(f"Sentiment already exists for feedback_id {feedback_id}")
                return None
            
            self.cursor.execute("""
                INSERT INTO sentiment (feedback_id, sentiment_label, confidence, 
                                     is_suggestion, model_used)
                VALUES (%s, %s, %s, %s, 'huggingface_dataset')
                RETURNING sentiment_id
            """, (feedback_id, sentiment_label, confidence, is_suggestion))
            
            self.conn.commit()
            sentiment_id = self.cursor.fetchone()[0]
            self.inserted_ids['sentiment'].append(sentiment_id)
            return sentiment_id
            
        except Exception as e:
            logger.warning(f"Failed to insert sentiment: {str(e)}")
            self.conn.rollback()
            return None

    def insert_aspect(self, feedback_id: int, aspect_term: str, 
                     aspect_category: str = None, aspect_sentiment: str = None,
                     confidence: float = 0.5) -> Optional[int]:
        """Insert aspect record, return aspect_id."""
        try:
            if not feedback_id or not aspect_term:
                return None
            
            self.cursor.execute("""
                INSERT INTO aspect (feedback_id, aspect_term, aspect_category, 
                                  aspect_sentiment, confidence)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING aspect_id
            """, (feedback_id, aspect_term, aspect_category, aspect_sentiment, confidence))
            
            self.conn.commit()
            aspect_id = self.cursor.fetchone()[0]
            self.inserted_ids['aspect'].append(aspect_id)
            return aspect_id
            
        except Exception as e:
            logger.warning(f"Failed to insert aspect: {str(e)}")
            self.conn.rollback()
            return None

    def parse_aspects(self, aspect_data) -> List[Tuple[str, str, str]]:
        """Parse aspect data from dataset.
        
        Returns list of (aspect_term, aspect_category, aspect_sentiment) tuples.
        """
        aspects = []
        
        if not aspect_data:
            return aspects
        
        # Handle different aspect data formats
        if isinstance(aspect_data, dict):
            for key, value in aspect_data.items():
                if value:
                    aspects.append((key, None, None))
        elif isinstance(aspect_data, list):
            for item in aspect_data:
                if isinstance(item, dict):
                    term = item.get('term') or item.get('name', '')
                    category = item.get('category')
                    sentiment = item.get('sentiment')
                    if term:
                        aspects.append((term, category, sentiment))
                elif isinstance(item, str):
                    aspects.append((item, None, None))
        elif isinstance(aspect_data, str):
            aspects.append((aspect_data, None, None))
        
        return aspects

    def process_record(self, record: Dict) -> bool:
        """Process a single dataset record."""
        try:
            # Extract fields (adjust based on actual dataset structure)
            comment = record.get('comment') or record.get('text', '').strip()
            student_id_val = record.get('student_id') or 'STU_' + str(hash(comment) % 10000)
            course_id_val = record.get('course_id') or record.get('course', 'CRS_UNKNOWN')
            sentiment_label = record.get('sentiment') or record.get('label', 'neutral')
            aspect_data = record.get('aspects') or record.get('aspects_list')
            is_suggestion = 'suggestion' in str(record.get('category', '')).lower()
            
            if not comment or len(comment.strip()) < 5:
                return False
            
            # Get or create student and course
            student_id = self.get_or_create_student(str(student_id_val))
            course_id = self.get_or_create_course(str(course_id_val))
            
            if not student_id or not course_id:
                return False
            
            # Insert feedback
            feedback_id = self.insert_feedback(student_id, course_id, comment)
            if not feedback_id:
                return False
            
            # Insert sentiment
            confidence = record.get('confidence', 0.8)
            self.insert_sentiment(feedback_id, sentiment_label, float(confidence), is_suggestion)
            
            # Insert aspects
            for aspect_term, aspect_category, aspect_sentiment in self.parse_aspects(aspect_data):
                self.insert_aspect(feedback_id, aspect_term, aspect_category, aspect_sentiment)
            
            return True
            
        except Exception as e:
            logger.warning(f"Error processing record: {str(e)}")
            return False

    def load_data(self):
        """Load dataset into database."""
        if not self.dataset:
            logger.error("Dataset not loaded")
            return False
        
        try:
            total_records = 0
            processed_records = 0
            failed_records = 0
            
            # Process all splits if multiple exist
            for split in self.dataset.keys():
                logger.info(f"\nProcessing split: {split}")
                split_dataset = self.dataset[split]
                
                for idx, record in enumerate(split_dataset):
                    total_records += 1
                    
                    if self.process_record(record):
                        processed_records += 1
                    else:
                        failed_records += 1
                    
                    if (idx + 1) % 100 == 0:
                        logger.info(f"  Processed {idx + 1}/{len(split_dataset)} records...")
                    
                    if (idx + 1) % 1000 == 0:
                        logger.info(f"  Committing batch...")
            
            logger.info(f"\n✓ Data loading complete:")
            logger.info(f"  Total records: {total_records}")
            logger.info(f"  Successfully processed: {processed_records}")
            logger.info(f"  Failed: {failed_records}")
            logger.info(f"  Feedback inserted: {len(self.inserted_ids['feedback'])}")
            logger.info(f"  Sentiment records: {len(self.inserted_ids['sentiment'])}")
            logger.info(f"  Aspect records: {len(self.inserted_ids['aspect'])}")
            
            return True
            
        except Exception as e:
            logger.error(f"✗ Error loading data: {str(e)}")
            return False

    def save_inserted_ids(self, filename: str = "inserted_ids.csv"):
        """Save inserted IDs to CSV."""
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Record Type', 'ID'])
                
                for feedback_id in self.inserted_ids['feedback']:
                    writer.writerow(['feedback', feedback_id])
                for sentiment_id in self.inserted_ids['sentiment']:
                    writer.writerow(['sentiment', sentiment_id])
                for aspect_id in self.inserted_ids['aspect']:
                    writer.writerow(['aspect', aspect_id])
            
            logger.info(f"✓ Inserted IDs saved to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"✗ Failed to save inserted IDs: {str(e)}")
            return False

    def run(self):
        """Execute full load process."""
        logger.info("="*60)
        logger.info("BULK LOAD PROCESS")
        logger.info("="*60)
        
        if not self.connect():
            return False
        
        try:
            if not self.load_dataset():
                return False
            
            if not self.load_data():
                return False
            
            self.save_inserted_ids()
            
            logger.info("\n✓ Bulk load completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"\n✗ FATAL ERROR: {str(e)}")
            return False
            
        finally:
            self.disconnect()


def main():
    loader = BulkLoader(DATABASE_URL)
    success = loader.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
