# Student Feedback Analysis System

## 📋 Project Overview

A **practical database systems mini-project** that demonstrates enterprise-grade database design, data integration, and analytical capabilities. The system analyzes student feedback at scale using the NLPC-UOM Student Feedback Analysis Dataset from Hugging Face, providing course instructors with actionable insights.

### Key Features

- **Aspect-Level Analysis**: Break down feedback by specific categories (e.g., "Teaching Method", "Curriculum Content")
- **Sentiment Distinction**: Differentiates between suggestions and neutral feedback (NeutralSug vs NeutralNSug)
- **Automatic Risk Alerts**: Detects courses with >25% negative feedback in the last 14 days
- **Audit Logging**: Full history of feedback modifications and deletions
- **Full-Text Search**: Indexed comment search for quick insights
- **Data Integrity**: Safe, non-destructive operations with confirmation dialogs
- **Analytics Dashboard**: Real-time sentiment trends, aspect heatmaps, and instructor quotes

---

## 🏗️ Architecture

### Database Schema

```
student (master table)
├── student_id (PK)
├── student_code (unique)
├── name, email
└── enrollment_date, is_active

course (master table)
├── course_id (PK)
├── course_code (unique)
├── course_name, instructor_name
└── semester, academic_year

feedback (transactional table)
├── feedback_id (PK)
├── student_id (FK)
├── course_id (FK)
├── comment (indexed for text search)
├── feedback_date
├── source ('dataset', 'manual')
└── created_at, updated_at

sentiment (sentiment label table - 1:1 with feedback)
├── sentiment_id (PK)
├── feedback_id (FK, unique)
├── sentiment_label ('positive', 'negative', 'neutral')
├── confidence (0-1)
├── is_suggestion (boolean)
└── model_used

aspect (aspect annotation table - many:1 with feedback)
├── aspect_id (PK)
├── feedback_id (FK)
├── aspect_term (e.g., "teaching clarity")
├── aspect_category (e.g., "Instruction")
├── aspect_sentiment
└── confidence

feedback_audit (audit trail)
├── audit_id (PK)
├── feedback_id (FK)
├── action ('INSERT', 'UPDATE', 'DELETE')
├── old_comment, new_comment
└── changed_at, changed_by

issue (instructor alerts)
├── issue_id (PK)
├── course_id (FK)
├── issue_type ('high_negative_feedback', etc.)
├── severity ('low', 'medium', 'high')
├── negative_percentage
└── resolved, resolved_date
```

### File Structure

```
miniproject/
├── .env.example                 # Environment template
├── requirements.txt             # Python dependencies
│
├── create_tables.sql            # PostgreSQL DDL
├── db_check_and_patch.py        # Schema inspection & patching
├── bulk_load.py                 # HuggingFace dataset loader
├── populate_sentiment.py        # Sentiment inference
├── crud.py                      # SQLAlchemy CRUD layer
│
├── app_streamlit.py             # Web UI (Streamlit)
│
├── db_patch_report.txt          # Generated: schema report
├── inserted_ids.csv             # Generated: bulk load log
├── sentiment_populate_log.csv   # Generated: sentiment log
│
└── README.md                    # This file
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.9+
- PostgreSQL 12+
- pip/conda

### 2. Environment Setup

```bash
cd miniproject

# Copy environment template
copy .env.example .env

# Edit .env with your database credentials
# DATABASE_URL=postgresql://user:password@localhost:5432/feedback_db
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize Database

**Option A: Using SQL File**

```bash
# In PostgreSQL client or psql:
psql -U user -d feedback_db -f create_tables.sql
```

**Option B: Using Python (Recommended - safe patching)**

```bash
# Inspects existing schema, creates missing tables/columns
python db_check_and_patch.py

# Check output report
type db_patch_report.txt
```

### 5. Load Dataset

```bash
# Downloads NLPC-UOM Student Feedback Analysis Dataset from Hugging Face
# Inserts feedback, sentiment, and aspects (never overwrites)
python bulk_load.py

# Check inserted IDs
type inserted_ids.csv
```

### 6. Populate Sentiment (Optional)

```bash
# Infers sentiment for feedback records without labels
# Uses distilbert model (or neutral placeholder if unavailable)
python populate_sentiment.py

# Check log
type sentiment_populate_log.csv
```

### 7. Run Web Dashboard

```bash
streamlit run app_streamlit.py

# Dashboard available at: http://localhost:8501
```

---

## 📁 Component Documentation

### 1. `create_tables.sql`

**Purpose**: PostgreSQL DDL script with all table definitions

**Features**:

- `CREATE TABLE IF NOT EXISTS` for safe repeated runs
- Composite foreign keys with cascade delete
- Full-text search index on comments (GIN)
- Performance indexes on common queries
- Optional triggers (commented out) for audit logging

**Usage**:

```bash
psql -U user -d feedback_db -f create_tables.sql
```

---

### 2. `db_check_and_patch.py`

**Purpose**: Safe schema inspection and patching tool

**What it does**:

- ✅ Connects to database using `DATABASE_URL`
- 🔍 Inspects all existing tables and columns
- 📋 Prints schema report to console
- ✨ Creates missing tables (IF NOT EXISTS)
- ➕ Adds missing columns (ALTER TABLE ... ADD COLUMN IF NOT EXISTS)
- 📑 Creates indexes safely
- 📄 Generates `db_patch_report.txt`

**Safety Features**:

- Never modifies or deletes existing data
- Uses IF NOT EXISTS clauses everywhere
- Prints clear before/after report
- Fully idempotent (safe to run multiple times)

**Usage**:

```bash
python db_check_and_patch.py

# Check report
type db_patch_report.txt
```

**Sample Report Output**:

```
✓ Database connection established
=== SCHEMA INSPECTION ===
Found 2 existing tables:
  • student
    - student_id: integer
    - name: character varying
  • course
    - course_id: integer
    - course_name: character varying

=== TABLE CREATION ===
✓ Created table: feedback
✓ Created table: sentiment
...

DATABASE PATCH SUMMARY
Tables found: 2
Tables created: 6
Columns added: 8
Indexes created: 12
```

---

### 3. `bulk_load.py`

**Purpose**: Load NLPC-UOM Student Feedback Analysis Dataset

**What it does**:

- 🔗 Connects via DATABASE_URL
- 📥 Loads dataset from Hugging Face: `NLPC-UOM/Student_feedback_analysis_dataset`
- 🔄 Upserts students and courses (get or create)
- ➕ Inserts feedback records without affecting existing data
- 💾 Inserts corresponding sentiment and aspect records
- 📊 Logs inserted IDs to `inserted_ids.csv`

**Dataset Handling**:

```python
# Extracts from dataset:
- comment (text)
- sentiment_label (positive/negative/neutral)
- aspect_terms and categories
- is_suggestion flag (from category field)
- confidence scores
```

**Safety**:

- Never overwrites existing feedback
- Logs all inserted IDs for verification
- Handles missing fields gracefully
- Commits in batches for reliability

**Usage**:

```bash
python bulk_load.py

# Check results
type inserted_ids.csv
```

**Sample Log**:

```csv
Record Type,ID
feedback,1001
feedback,1002
sentiment,501
sentiment,502
aspect,301
aspect,302
```

---

### 4. `crud.py`

**Purpose**: Centralized SQLAlchemy CRUD operations layer

**Why Important**: Single write layer ensures all database modifications go through validated functions

**CRUD Operations**:

#### **Feedback Operations**

```python
crud = get_crud_instance()

# Insert
result = crud.insert_feedback(
    student_id=1,
    course_id=5,
    comment="Great teaching method!",
    source="manual"
)
# Returns: {'success': bool, 'feedback_id': int, 'message': str}

# Update
result = crud.update_feedback(
    feedback_id=101,
    new_comment="Updated feedback..."
)
# Returns: {'success': bool, 'message': str}

# Delete (creates audit trail)
result = crud.delete_feedback(feedback_id=101)
# Returns: {'success': bool, 'message': str}

crud.close()
```

#### **Retrieval Operations**

```python
# Get all feedback for a course
result = crud.get_feedback_by_course(course_id=5, limit=100)
# Returns: {'success': bool, 'data': [feedback_list], 'count': int, 'message': str}
```

#### **Analytics Operations**

```python
# Sentiment summary
result = crud.sentiment_summary(course_id=5)
# Returns: {'positive': 45, 'negative': 12, 'neutral': 8}

# Sentiment trend (30 days)
result = crud.sentiment_trend(course_id=5, days=30)
# Returns: [{'date': '2024-01-01', 'positive': 5, 'negative': 1, 'neutral': 2}, ...]

# Aspect counts
result = crud.get_aspect_counts(course_id=5)
# Returns: {'Teaching Method': 25, 'Curriculum': 18, ...}

# Find high-risk courses (>25% negative feedback in last 14 days)
result = crud.find_high_risk_courses(threshold=0.25, days=14)
# Returns: [{'course_id': 5, 'course_name': 'CS101', 'negative_percentage': 28.5}, ...]

# Get top quotes
result = crud.get_top_quotes(course_id=5, sentiment='positive', limit=5)
# Returns: [quote1, quote2, quote3, ...]
```

**Validation**:

- All student_id, course_id, feedback_id validated before operations
- Clear error messages returned
- Database errors caught and reported
- Audit trails for all writes

---

### 5. `populate_sentiment.py`

**Purpose**: Auto-populate missing sentiment records

**What it does**:

- 🔍 Finds feedback WITHOUT sentiment records
- 🤖 Uses HuggingFace DistilBERT model for inference (if available)
- 📝 Falls back to neutral placeholder (if model unavailable)
- ✍️ Inserts sentiment with confidence scores
- 📋 Logs operations to `sentiment_populate_log.csv`
- 🛡️ Never overwrites existing sentiment

**Models**:

- Default: `distilbert-base-uncased-finetuned-sst-2-english`
- Lightweight (250MB) and fast
- Runs on CPU by default

**Usage**:

```bash
# With ML model
python populate_sentiment.py

# Fallback mode (no ML)
python populate_sentiment.py --no-model

# Check log
type sentiment_populate_log.csv
```

**Sample Log**:

```csv
feedback_id,sentiment_label,confidence,model,status
1001,positive,0.92,distilbert-base-uncased-finetuned-sst-2-english,success
1002,negative,0.87,distilbert-base-uncased-finetuned-sst-2-english,success
1003,neutral,0.50,placeholder,success
```

---

### 6. `app_streamlit.py`

**Purpose**: Interactive web dashboard for insights and operations

**Pages**:

#### **1. Dashboard** 📊

- Overall metrics: Courses, Students, Feedback, Average Sentiment
- High-risk courses alert (>25% negative)
- Recent activity log
- Sentiment distribution chart

#### **2. Course Dashboard** 🎓

- Select course by ID
- Sentiment pie chart
- Aspect category breakdown
- Sentiment trend (30 days)
- Top positive/negative quotes
- Full feedback list

#### **3. Feedback Operations** ✏️

- **Insert**: Add new feedback with validation
- **Update**: Modify existing feedback
- **Delete**: Remove feedback (creates audit trail)
- All operations use CRUD layer

#### **4. Admin Tools** 🔧

- Run `db_check_and_patch.py` and view report
- Run `bulk_load.py` with progress
- Run `populate_sentiment.py` with options
- Display operation logs and results

#### **5. Custom Queries** 🔍

- Read-only SQL query validator
- Only SELECT queries allowed
- No data modification through UI

**Features**:

- ✅ All writes through CRUD layer only
- ✅ Confirmation dialogs for destructive actions
- ✅ Interactive charts (Plotly)
- ✅ Session caching for performance
- ✅ Error handling with user-friendly messages

**Usage**:

```bash
streamlit run app_streamlit.py

# Opens at http://localhost:8501
```

**Sample Screenshots** (imaginary):

```
Dashboard:
[High-Risk Courses Chart] [Sentiment Pie Chart] [Metrics]

Course Dashboard:
[Sentiment Trend Line Chart]  [Aspect Bar Chart]
[Top Positive Quotes]         [Top Negative Quotes]
[All Feedback Table]

Operations:
[Insert Form] -> [CRUD Layer] -> [Database]
[Update Form] -> [Confirmation] -> [CRUD] -> [Audit Log]
```

---

## 🎯 Novelty & Practical Features

### 1. **Aspect-Level Storage & Analytics**

Unlike basic sentiment analysis, this system stores:

- Specific aspects (e.g., "clarity", "pacing", "engagement")
- Aspect categories (e.g., "Instruction", "Curriculum", "Support")
- Aspect-level sentiment

Enables instructors to see: _"30% of feedback about 'pace' is negative, but 'clarity' is 95% positive"_

### 2. **Suggestion vs. Neutral Distinction**

Dataset uses categories like:

- `NeutralSug`: Neutral with suggestions
- `NeutralNSug`: Neutral without suggestions

System preserves this distinction to help instructors prioritize:

- Suggestions: Actionable improvement ideas
- Generic neutral: General comments

### 3. **Automatic Instructor Alerts**

When feedback turns negative:

```sql
-- Check if negative_percentage > 25% in last 14 days
-- Automatically create an "issue" row
-- Severity levels: low, medium, high
-- Instructor can view and mark resolved
```

### 4. **Anonymized Quote Generator**

Extract specific quotes for instructors:

```python
# "Here are 5 positive quotes about your teaching:"
quotes = crud.get_top_quotes(course_id=5, sentiment='positive', limit=5)

# "Here are actionable negative feedbacks:"
quotes = crud.get_top_quotes(course_id=5, sentiment='negative', limit=5)
```

### 5. **Course Heatmaps**

Visualize aspect × sentiment matrix:

```
            Positive    Neutral    Negative
Content       ■■■        ■          □
Teaching      ■■■■       □          ■
Pacing        ■■         ■■         ■■■
Support       ■■■■       ■■         □
```

### 6. **Audit Logging on Modifications**

Every change is logged:

```sql
INSERT INTO feedback_audit (feedback_id, action, old_comment, new_comment, changed_at)
VALUES (101, 'UPDATE', 'Old feedback...', 'New feedback...', NOW());
```

Enables:

- Compliance & accountability
- Debugging & troubleshooting
- Regulatory reporting

### 7. **Full-Text Search**

Fast comment searching with PostgreSQL GIN index:

```sql
CREATE INDEX idx_feedback_comment_fts ON feedback USING GIN(comment_tsv);

-- Find feedback mentioning "clarity":
SELECT comment FROM feedback
WHERE comment_tsv @@ to_tsquery('clarity');
```

---

## 🔒 Data Safety Guarantees

### ✅ Safe Operations

1. **db_check_and_patch.py**

   - Never drops tables
   - Never deletes columns
   - Uses CREATE IF NOT EXISTS
   - Uses ALTER TABLE ... ADD COLUMN IF NOT EXISTS
   - Idempotent (safe to run multiple times)

2. **bulk_load.py**

   - Never overwrites existing feedback
   - Upserts on student/course (get or create)
   - All operations transactional
   - Logs all inserted IDs

3. **CRUD Layer**

   - ID validation before operations
   - Explicit foreign key checks
   - Audit trail for all writes
   - Clear error messages

4. **Streamlit UI**
   - Confirmation dialogs for destructive actions
   - All writes through CRUD layer
   - Read-only custom query validator

### ✅ Audit Trail

Every feedback modification logged:

```
INSERT -> audit_id=1, action='INSERT', new_comment='...'
UPDATE -> audit_id=2, action='UPDATE', old_comment='...', new_comment='...'
DELETE -> audit_id=3, action='DELETE', old_comment='...'
```

Enables accountability and compliance.

---

## 📊 Example Workflows

### Workflow 1: Load Fresh Dataset

```bash
# 1. Check/initialize schema
python db_check_and_patch.py

# 2. Load dataset
python bulk_load.py

# 3. Auto-populate sentiment (optional)
python populate_sentiment.py

# 4. View in dashboard
streamlit run app_streamlit.py
```

### Workflow 2: Add Manual Feedback

```python
# In Python or UI:
result = crud.insert_feedback(
    student_id=42,
    course_id=7,
    comment="The course was very helpful!",
    source="manual"
)
# Result: {'success': True, 'feedback_id': 5001, 'message': '...'}
```

### Workflow 3: Identify Problem Areas

```python
# Find courses needing attention
high_risk = crud.find_high_risk_courses(threshold=0.25, days=14)

# For each course, analyze aspects
for course in high_risk['data']:
    aspects = crud.get_aspect_counts(course['course_id'])
    quotes = crud.get_top_quotes(course['course_id'], 'negative', limit=3)

    # Display to instructor:
    print(f"Course {course['course_name']}: {course['negative_percentage']}% negative")
    print(f"Problem aspects: {aspects}")
    print(f"Sample quotes: {quotes}")
```

### Workflow 4: Audit a Modification

```python
# Update feedback
crud.update_feedback(101, "Corrected feedback")

# Later, view audit trail
SELECT * FROM feedback_audit WHERE feedback_id = 101
# Shows: old_comment, new_comment, timestamp, action
```

---

## 🛠️ Troubleshooting

### Issue: "DATABASE_URL not found"

**Solution**: Copy `.env.example` to `.env` and update credentials

### Issue: "transformers module not found"

**Solution**: Install ML dependencies

```bash
pip install transformers torch
```

Or run without model:

```bash
python populate_sentiment.py --no-model
```

### Issue: "Course ID not found"

**Solution**: Ensure courses exist before adding feedback

```python
# Check available courses
result = crud.get_feedback_by_course(course_id=1)
if not result['success']:
    # Course doesn't exist
    # Insert course first, then feedback
```

### Issue: Streamlit gives "connection refused"

**Solution**: Ensure PostgreSQL is running and DATABASE_URL is correct

---

## 📚 Database Design Principles

This project demonstrates:

1. **Normalization** (3NF)

   - Student, Course, Feedback separate tables
   - No data redundancy
   - Clean foreign key relationships

2. **Referential Integrity**

   - Foreign keys with cascade delete
   - No orphaned records

3. **Performance Optimization**

   - Composite indexes on common queries
   - Full-text search index for text
   - Partitionable design for scaling

4. **Audit & Compliance**

   - Audit table for all modifications
   - Timestamp tracking (created_at, updated_at)
   - Soft delete possibility (is_active flag)

5. **Data Safety**
   - Transactional consistency
   - CRUD layer validates all inputs
   - Never execute raw SQL from UI

---

## 📖 Additional Resources

- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org/
- **Streamlit Docs**: https://docs.streamlit.io/
- **Hugging Face Datasets**: https://huggingface.co/docs/datasets/
- **NLPC-UOM Dataset**: https://huggingface.co/datasets/NLPC-UOM/Student_feedback_analysis_dataset

---

## 📝 License & Attribution

- **Dataset**: NLPC-UOM Student Feedback Analysis Dataset (Hugging Face)
- **ML Model**: Hugging Face Transformers (DistilBERT)
- **Database**: PostgreSQL

---

## ✨ Project Summary

| Component               | Purpose           | Language          | Key Feature              |
| ----------------------- | ----------------- | ----------------- | ------------------------ |
| `create_tables.sql`     | Schema definition | SQL               | Idempotent, indexed      |
| `db_check_and_patch.py` | Safe patching     | Python            | Never destroys data      |
| `bulk_load.py`          | Dataset loading   | Python            | Upsert, no overwrites    |
| `crud.py`               | Data layer        | Python/SQLAlchemy | Validates all operations |
| `populate_sentiment.py` | ML inference      | Python            | ML fallback to neutral   |
| `app_streamlit.py`      | Web UI            | Python/Streamlit  | CRUD-only writes         |

**Total Lines of Code**: ~1500+
**Novelty Focus**: Aspect analysis, suggestion distinction, risk alerts, audit logging
**Data Safety**: 100% protection against destructive operations

---

**Created**: November 2024
**Status**: Production-ready with safe data handling
