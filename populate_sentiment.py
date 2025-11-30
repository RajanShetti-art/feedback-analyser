"""
populate_sentiment.py

Populate sentiment records for feedback without sentiment labels.
- Finds feedback entries with no sentiment row
- Uses HuggingFace model for inference if available
- Falls back to placeholder neutral sentiment
- Never overwrites existing sentiment records
- Logs operations to CSV
"""

import os
import sys
import csv
import logging
from datetime import datetime
from typing import Optional, List, Tuple

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv

# Optional ML dependencies
try:
    from transformers import pipeline
    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False
    print("Warning: transformers not installed. Using neutral sentiment for all feedback.")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')
SENTIMENT_MODEL = os.getenv('SENTIMENT_MODEL', 'distilbert-base-uncased-finetuned-sst-2-english')

if not DATABASE_URL:
    logger.error("DATABASE_URL not found in .env file")
    sys.exit(1)


class SentimentPopulator:
    """Populate sentiment records for feedback."""
    
    def __init__(self, database_url: str, use_model: bool = True):
        self.database_url = database_url
        self.conn = None
        self.cursor = None
        self.use_model = use_model and HAS_TRANSFORMERS
        self.sentiment_classifier = None
        self.log_entries = []
        self.processed_count = 0
        self.skipped_count = 0
        self.error_count = 0
    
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
    
    def load_sentiment_model(self):
        """Load sentiment classification model."""
        if not self.use_model:
            logger.info("ℹ ML model disabled. Will use neutral sentiment.")
            return True
        
        try:
            logger.info(f"Loading sentiment model: {SENTIMENT_MODEL}...")
            self.sentiment_classifier = pipeline(
                "sentiment-analysis",
                model=SENTIMENT_MODEL,
                device=-1  # CPU only; use 0 for GPU
            )
            logger.info("✓ Sentiment model loaded successfully")
            return True
        except Exception as e:
            logger.warning(f"✗ Failed to load model: {str(e)}")
            logger.info("ℹ Falling back to neutral sentiment")
            self.sentiment_classifier = None
            return True
    
    def classify_sentiment(self, text: str) -> Tuple[str, float]:
        """Classify sentiment of text.
        
        Returns:
            (sentiment_label, confidence)
        """
        if not self.sentiment_classifier or not text or len(text.strip()) < 5:
            return ('neutral', 0.5)
        
        try:
            # Truncate text if too long
            text = text[:512]
            result = self.sentiment_classifier(text)[0]
            
            label = result['label'].lower()
            confidence = result['score']
            
            # Map model labels to our standard labels
            if 'positive' in label or 'pos' in label:
                return ('positive', confidence)
            elif 'negative' in label or 'neg' in label:
                return ('negative', confidence)
            else:
                return ('neutral', confidence)
        
        except Exception as e:
            logger.warning(f"Classification error: {str(e)}")
            return ('neutral', 0.5)
    
    def find_feedback_without_sentiment(self) -> List[Tuple[int, str]]:
        """Find feedback records without sentiment.
        
        Returns:
            List of (feedback_id, comment) tuples
        """
        try:
            self.cursor.execute("""
                SELECT f.feedback_id, f.comment
                FROM feedback f
                LEFT JOIN sentiment s ON f.feedback_id = s.feedback_id
                WHERE s.sentiment_id IS NULL
                AND f.comment IS NOT NULL
                AND LENGTH(f.comment) > 4
                ORDER BY f.feedback_id
            """)
            
            results = self.cursor.fetchall()
            logger.info(f"Found {len(results)} feedback records without sentiment")
            return results
        
        except Exception as e:
            logger.error(f"Query failed: {str(e)}")
            return []
    
    def insert_sentiment(self, feedback_id: int, sentiment_label: str, 
                        confidence: float, model_name: str) -> bool:
        """Insert sentiment record."""
        try:
            # Double-check no sentiment exists
            self.cursor.execute(
                "SELECT sentiment_id FROM sentiment WHERE feedback_id = %s",
                (feedback_id,)
            )
            
            if self.cursor.fetchone():
                logger.debug(f"Sentiment already exists for feedback {feedback_id}")
                self.skipped_count += 1
                return False
            
            # Insert sentiment
            self.cursor.execute("""
                INSERT INTO sentiment (feedback_id, sentiment_label, confidence, 
                                     model_used, is_suggestion)
                VALUES (%s, %s, %s, %s, FALSE)
            """, (feedback_id, sentiment_label, confidence, model_name))
            
            self.conn.commit()
            self.processed_count += 1
            
            self.log_entries.append({
                'feedback_id': feedback_id,
                'sentiment_label': sentiment_label,
                'confidence': confidence,
                'model': model_name,
                'status': 'success'
            })
            
            logger.debug(f"✓ Inserted sentiment for feedback {feedback_id}")
            return True
        
        except Exception as e:
            self.conn.rollback()
            self.error_count += 1
            
            self.log_entries.append({
                'feedback_id': feedback_id,
                'sentiment_label': '',
                'confidence': 0,
                'model': '',
                'status': f'error: {str(e)}'
            })
            
            logger.warning(f"✗ Failed to insert sentiment for {feedback_id}: {str(e)}")
            return False
    
    def process_feedback(self, feedback_list: List[Tuple[int, str]]):
        """Process feedback list and populate sentiments."""
        logger.info(f"\nProcessing {len(feedback_list)} feedback records...")
        
        for idx, (feedback_id, comment) in enumerate(feedback_list):
            try:
                # Classify sentiment
                if self.sentiment_classifier:
                    sentiment_label, confidence = self.classify_sentiment(comment)
                    model_name = SENTIMENT_MODEL
                else:
                    sentiment_label = 'neutral'
                    confidence = 0.5
                    model_name = 'placeholder'
                
                # Insert into database
                self.insert_sentiment(feedback_id, sentiment_label, confidence, model_name)
                
                if (idx + 1) % 50 == 0:
                    logger.info(f"  Processed {idx + 1}/{len(feedback_list)} records...")
            
            except Exception as e:
                logger.error(f"Error processing feedback {feedback_id}: {str(e)}")
                self.error_count += 1
    
    def save_log(self, filename: str = "sentiment_populate_log.csv"):
        """Save operation log to CSV."""
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                if self.log_entries:
                    writer = csv.DictWriter(f, fieldnames=self.log_entries[0].keys())
                    writer.writeheader()
                    writer.writerows(self.log_entries)
            
            logger.info(f"✓ Log saved to {filename}")
            return True
        
        except Exception as e:
            logger.error(f"✗ Failed to save log: {str(e)}")
            return False
    
    def print_summary(self):
        """Print processing summary."""
        logger.info("\n" + "="*60)
        logger.info("SENTIMENT POPULATION SUMMARY")
        logger.info("="*60)
        logger.info(f"Processed: {self.processed_count}")
        logger.info(f"Skipped (already has sentiment): {self.skipped_count}")
        logger.info(f"Errors: {self.error_count}")
        logger.info(f"Model used: {SENTIMENT_MODEL if self.sentiment_classifier else 'placeholder'}")
        logger.info("="*60 + "\n")
    
    def run(self):
        """Execute full sentiment population process."""
        logger.info("="*60)
        logger.info("SENTIMENT POPULATION PROCESS")
        logger.info("="*60)
        
        if not self.connect():
            return False
        
        try:
            self.load_sentiment_model()
            
            feedback_list = self.find_feedback_without_sentiment()
            if not feedback_list:
                logger.info("No feedback records to process")
                return True
            
            self.process_feedback(feedback_list)
            self.print_summary()
            self.save_log()
            
            return True
        
        except Exception as e:
            logger.error(f"Fatal error: {str(e)}")
            return False
        
        finally:
            self.disconnect()


def main():
    # Check if model should be used
    use_model = '--no-model' not in sys.argv
    
    populator = SentimentPopulator(DATABASE_URL, use_model=use_model)
    success = populator.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
