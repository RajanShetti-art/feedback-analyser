-- PostgreSQL DDL for Student Feedback Analysis System
-- Safe to run multiple times with IF NOT EXISTS clauses
-- Supports aspect-level analysis with suggestion distinctions

-- Student table
CREATE TABLE IF NOT EXISTS student (
    student_id SERIAL PRIMARY KEY,
    student_code VARCHAR(50) UNIQUE,
    name VARCHAR(255),
    email VARCHAR(255),
    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Course table
CREATE TABLE IF NOT EXISTS course (
    course_id SERIAL PRIMARY KEY,
    course_code VARCHAR(50) UNIQUE,
    course_name VARCHAR(255) NOT NULL,
    instructor_name VARCHAR(255),
    semester VARCHAR(20),
    academic_year VARCHAR(10),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Feedback table (main feedback records)
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES student(student_id) ON DELETE SET NULL,
    course_id INTEGER REFERENCES course(course_id) ON DELETE SET NULL,
    comment TEXT,
    comment_tsv TSVECTOR,  -- Full-text search vector
    feedback_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(50) DEFAULT 'dataset',  -- 'dataset', 'manual', etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sentiment table (sentiment labels for feedback)
CREATE TABLE IF NOT EXISTS sentiment (
    sentiment_id SERIAL PRIMARY KEY,
    feedback_id INTEGER UNIQUE REFERENCES feedback(feedback_id) ON DELETE CASCADE,
    sentiment_label VARCHAR(50),  -- 'positive', 'negative', 'neutral'
    confidence FLOAT DEFAULT 0.5,
    is_suggestion BOOLEAN DEFAULT FALSE,  -- Distinguish suggestion vs neutral
    model_used VARCHAR(100),  -- Which model generated this
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Aspect table (aspect-level annotations)
CREATE TABLE IF NOT EXISTS aspect (
    aspect_id SERIAL PRIMARY KEY,
    feedback_id INTEGER REFERENCES feedback(feedback_id) ON DELETE CASCADE,
    aspect_term VARCHAR(100),  -- e.g., "content", "teaching method"
    aspect_category VARCHAR(100),  -- e.g., "Curriculum", "Instruction"
    aspect_sentiment VARCHAR(50),  -- sentiment for this aspect
    confidence FLOAT DEFAULT 0.5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Issue/Alert table (for instructor alerts)
CREATE TABLE IF NOT EXISTS issue (
    issue_id SERIAL PRIMARY KEY,
    course_id INTEGER NOT NULL REFERENCES course(course_id) ON DELETE CASCADE,
    issue_type VARCHAR(50),  -- 'high_negative_feedback', 'urgent_aspect'
    severity VARCHAR(20) DEFAULT 'medium',  -- 'low', 'medium', 'high'
    description TEXT,
    negative_percentage FLOAT,
    total_feedback_count INTEGER,
    trigger_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved BOOLEAN DEFAULT FALSE,
    resolved_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Feedback audit table (tracks changes to feedback)
CREATE TABLE IF NOT EXISTS feedback_audit (
    audit_id SERIAL PRIMARY KEY,
    feedback_id INTEGER NOT NULL,
    action VARCHAR(50),  -- 'INSERT', 'UPDATE', 'DELETE'
    old_comment TEXT,
    new_comment TEXT,
    changed_by VARCHAR(255) DEFAULT 'system',
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_feedback_student_id ON feedback(student_id);
CREATE INDEX IF NOT EXISTS idx_feedback_course_id ON feedback(course_id);
CREATE INDEX IF NOT EXISTS idx_feedback_date ON feedback(feedback_date DESC);
CREATE INDEX IF NOT EXISTS idx_sentiment_feedback_id ON sentiment(feedback_id);
CREATE INDEX IF NOT EXISTS idx_sentiment_label ON sentiment(sentiment_label);
CREATE INDEX IF NOT EXISTS idx_aspect_feedback_id ON aspect(feedback_id);
CREATE INDEX IF NOT EXISTS idx_aspect_category ON aspect(aspect_category);
CREATE INDEX IF NOT EXISTS idx_issue_course_id ON issue(course_id);
CREATE INDEX IF NOT EXISTS idx_issue_resolved ON issue(resolved);

-- Full-text search index on comments (GIN - faster for large tables)
CREATE INDEX IF NOT EXISTS idx_feedback_comment_fts ON feedback USING GIN(comment_tsvc);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_feedback_course_date ON feedback(course_id, feedback_date DESC);
CREATE INDEX IF NOT EXISTS idx_sentiment_course ON sentiment(feedback_id) 
    WHERE sentiment_label IN ('positive', 'negative');
CREATE INDEX IF NOT EXISTS idx_issue_course_unresolved ON issue(course_id, resolved);

-- OPTIONAL TRIGGERS (comment out if not needed, apply manually)
-- These triggers would maintain audit logs and updated_at timestamps
-- Uncomment and run manually if you want them enabled

/*
-- Trigger to update updated_at timestamp on feedback
CREATE OR REPLACE FUNCTION update_feedback_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER feedback_update_timestamp
BEFORE UPDATE ON feedback
FOR EACH ROW
EXECUTE FUNCTION update_feedback_timestamp();

-- Trigger to audit feedback changes
CREATE OR REPLACE FUNCTION audit_feedback_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        INSERT INTO feedback_audit (feedback_id, action, old_comment, changed_at)
        VALUES (OLD.feedback_id, 'DELETE', OLD.comment, CURRENT_TIMESTAMP);
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO feedback_audit (feedback_id, action, old_comment, new_comment, changed_at)
        VALUES (NEW.feedback_id, 'UPDATE', OLD.comment, NEW.comment, CURRENT_TIMESTAMP);
    ELSIF TG_OP = 'INSERT' THEN
        INSERT INTO feedback_audit (feedback_id, action, new_comment, changed_at)
        VALUES (NEW.feedback_id, 'INSERT', NEW.comment, CURRENT_TIMESTAMP);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER feedback_audit_trigger
AFTER INSERT OR UPDATE OR DELETE ON feedback
FOR EACH ROW
EXECUTE FUNCTION audit_feedback_changes();

-- Trigger to automatically create issues for high negative feedback
CREATE OR REPLACE FUNCTION check_negative_feedback()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.sentiment_label = 'negative' THEN
        -- This logic can be extended to check 14-day rolling negative %
        UPDATE issue SET description = 'New negative feedback detected'
        WHERE course_id = (SELECT course_id FROM feedback WHERE feedback_id = NEW.feedback_id)
        AND issue_type = 'high_negative_feedback'
        AND resolved = FALSE;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER check_negative_feedback_trigger
AFTER INSERT ON sentiment
FOR EACH ROW
EXECUTE FUNCTION check_negative_feedback();
*/
