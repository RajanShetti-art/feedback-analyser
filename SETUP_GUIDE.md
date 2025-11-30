# SETUP GUIDE - Student Feedback Analysis System

## Step 1: Environment Preparation

### Install Python 3.9+

```bash
# Check Python version
python --version

# Should output: Python 3.9.x or higher
```

### Install PostgreSQL 12+

- **Windows**: Download from https://www.postgresql.org/download/windows/
- **macOS**: `brew install postgresql`
- **Linux**: `sudo apt-get install postgresql postgresql-contrib`

After installation, verify:

```bash
psql --version
```

## Step 2: Create Database

Connect to PostgreSQL and create database:

```bash
# Open PostgreSQL prompt
psql -U postgres

# In PostgreSQL prompt:
CREATE DATABASE student_feedback_db;

# Create a user (optional but recommended)
CREATE USER feedback_admin WITH PASSWORD 'secure_password';
ALTER ROLE feedback_admin CREATEDB;
GRANT ALL PRIVILEGES ON DATABASE student_feedback_db TO feedback_admin;

# Quit
\q
```

## Step 3: Project Setup

```bash
# Navigate to project folder
cd miniproject

# Create .env file
copy .env.example .env

# Edit .env with your database credentials
# Use your preferred text editor to open .env
```

### Example .env file:

```
DATABASE_URL=postgresql://feedback_admin:secure_password@localhost:5432/student_feedback_db
HF_TOKEN=
SENTIMENT_MODEL=distilbert-base-uncased-finetuned-sst-2-english
STREAMLIT_SERVER_PORT=8501
```

## Step 4: Install Python Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import psycopg2; import sqlalchemy; print('✓ Core dependencies OK')"
```

## Step 5: Initialize Database Schema

**Option A: Using db_check_and_patch.py (Recommended)**

```bash
# Safe initialization - inspects and patches schema
python db_check_and_patch.py

# Review the generated report
type db_patch_report.txt  # Windows
cat db_patch_report.txt   # Mac/Linux
```

**Option B: Using SQL file directly**

```bash
# Connect to database and run SQL
psql -U feedback_admin -d student_feedback_db -f create_tables.sql
```

## Step 6: Load Dataset

```bash
# Download and load NLPC-UOM dataset
# This will take 5-10 minutes depending on internet speed
python bulk_load.py

# Check inserted records
type inserted_ids.csv
```

## Step 7: (Optional) Populate Sentiment

```bash
# Auto-classify sentiment for feedback
# Requires transformers library (already installed)
python populate_sentiment.py

# View results
type sentiment_populate_log.csv
```

## Step 8: Launch Web Dashboard

```bash
# Start Streamlit app
streamlit run app_streamlit.py

# Dashboard will open at http://localhost:8501
# Ctrl+C to stop server
```

---

## Testing the Installation

### Test 1: Database Connection

```bash
python -c "
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')
conn = psycopg2.connect(DATABASE_URL)
print('✓ Database connection OK')
conn.close()
"
```

### Test 2: CRUD Operations

```bash
python -c "
from crud import get_crud_instance
crud = get_crud_instance()
result = crud.sentiment_summary(1)
print(f'✓ CRUD operations OK: {result}')
crud.close()
"
```

### Test 3: HuggingFace Connectivity

```bash
python -c "
from datasets import load_dataset
print('Attempting to load dataset...')
# Note: First load downloads ~500MB, may take time
# Comment out if offline
# dataset = load_dataset('NLPC-UOM/Student_feedback_analysis_dataset')
print('✓ HuggingFace accessible')
"
```

---

## Common Issues & Solutions

### Issue 1: "psycopg2.OperationalError: could not connect to server"

**Cause**: PostgreSQL not running or wrong credentials
**Solution**:

```bash
# On Windows, check PostgreSQL service
services.msc  # Look for PostgreSQL

# On Mac/Linux, start PostgreSQL
# Mac: brew services start postgresql
# Linux: sudo systemctl start postgresql

# Verify DATABASE_URL in .env
```

### Issue 2: "ModuleNotFoundError: No module named 'psycopg2'"

**Solution**:

```bash
pip install psycopg2-binary
```

### Issue 3: "No module named 'transformers'"

**Solution** (for ML features):

```bash
pip install transformers torch
```

### Issue 4: "Streamlit port 8501 already in use"

**Solution**:

```bash
# Use different port
streamlit run app_streamlit.py --server.port=8502
```

### Issue 5: "Dataset download fails"

**Solution**:

- Check internet connection
- Set HuggingFace token if using private datasets:
  ```bash
  huggingface-cli login
  ```
- Or run bulk_load with manual data (edit bulk_load.py)

---

## File Descriptions Quick Reference

| File                    | Purpose                  | How to Run                                |
| ----------------------- | ------------------------ | ----------------------------------------- |
| `create_tables.sql`     | Database schema          | `psql -U user -d db -f create_tables.sql` |
| `db_check_and_patch.py` | Schema check & patch     | `python db_check_and_patch.py`            |
| `bulk_load.py`          | Load HuggingFace dataset | `python bulk_load.py`                     |
| `populate_sentiment.py` | Infer sentiment          | `python populate_sentiment.py`            |
| `crud.py`               | CRUD library             | Import in other files                     |
| `app_streamlit.py`      | Web dashboard            | `streamlit run app_streamlit.py`          |
| `requirements.txt`      | Dependencies             | `pip install -r requirements.txt`         |
| `.env.example`          | Environment template     | Copy to `.env` and edit                   |

---

## Production Checklist

- [ ] Database backed up
- [ ] `.env` file configured with production credentials
- [ ] DATABASE_URL uses strong password
- [ ] PostgreSQL SSL connections enabled (if remote DB)
- [ ] Firewall configured (port 5432 restricted, port 8501 firewalled)
- [ ] Streamlit authentication enabled (in production)
- [ ] Regular backups scheduled
- [ ] Audit logs monitored
- [ ] ML model cache directory writable (if using transformers)
- [ ] Database connection pooling configured (for high traffic)

---

## Advanced Configuration

### Using Different PostgreSQL Providers

**Amazon RDS**:

```
postgresql://user:password@instance.amazonaws.com:5432/database
```

**Google Cloud SQL**:

```
postgresql://user:password@cloudsql-proxy-IP:5432/database
```

**Azure Database for PostgreSQL**:

```
postgresql://user@server:password@server.postgres.database.azure.com:5432/database
```

### Enabling SSL for Database Connection

In `.env`:

```
DATABASE_URL=postgresql://user:password@host:5432/db?sslmode=require
```

### Running Streamlit in Production

```bash
# Use Streamlit Cloud (recommended)
# https://streamlit.io/cloud

# Or use systemd service (Linux)
[Unit]
Description=Streamlit App
After=network.target

[Service]
Type=simple
User=streamlit-user
WorkingDirectory=/path/to/miniproject
ExecStart=/usr/bin/python -m streamlit run app_streamlit.py --server.port=8501
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## Monitoring & Maintenance

### View Database Logs

```bash
# PostgreSQL logs location:
# Windows: C:\Program Files\PostgreSQL\14\data\log\
# Mac: /usr/local/var/log/postgres.log
# Linux: /var/log/postgresql/
```

### Monitor Feedback Growth

```python
# In Python:
from crud import get_crud_instance

crud = get_crud_instance()
for course_id in range(1, 11):
    result = crud.get_feedback_by_course(course_id, limit=1)
    print(f"Course {course_id}: {result['count']} feedback records")
```

### Check Disk Usage

```bash
# In PostgreSQL prompt:
psql -U feedback_admin -d student_feedback_db -c "
  SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
  FROM pg_tables
  ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
"
```

---

## Deployment Summary

1. **Local Development**: Follow steps 1-8 above
2. **Team Collaboration**: Share `.env.example`, use shared PostgreSQL instance
3. **Production**: Use managed PostgreSQL (AWS RDS, Google Cloud, Azure), enable SSL, backups
4. **Scaling**: Add read replicas for analytics queries, use connection pooling

---

**Setup Complete!** 🎉

Your Student Feedback Analysis System is now ready to use. Start with the web dashboard:

```bash
streamlit run app_streamlit.py
```

Then navigate to http://localhost:8501 to explore your data!
