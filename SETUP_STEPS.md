# 🚀 Complete Setup Guide - Student Feedback Analysis System

This guide will walk you through setting up the entire project in 5 simple steps.

---

## 📋 Prerequisites
- Windows PowerShell
- Internet connection
- ~5-10 minutes

---

## ✅ Step 1: Install PostgreSQL (2-3 minutes)

PostgreSQL is the database that stores all feedback data.

### Option A: Download & Install (Easiest)
1. Go to https://www.postgresql.org/download/windows/
2. Download the **Windows installer** (latest version, e.g., PostgreSQL 16)
3. Run the installer:
   - **Remember the password** you set for the `postgres` user (default is often `postgres`)
   - Keep all other settings as default
   - **Port should be 5432** (default)
4. Complete the installation and restart your computer if prompted

### Option B: Already Have PostgreSQL?
Skip to Step 2 and verify your connection works.

### Verify Installation
Open PowerShell and run:
```powershell
psql --version
```
You should see: `psql (PostgreSQL) 16.x` (or similar)

---

## 🔐 Step 2: Configure Database Credentials

The `.env` file tells the app how to connect to PostgreSQL.

### Edit the `.env` File
1. Open the file: `C:\Users\rajan\OneDrive\Desktop\miniproject\.env`
2. Find this line:
   ```
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/student_feedback_db
   ```
3. **Replace `postgres:postgres`** with your PostgreSQL credentials:
   - **If you installed PostgreSQL with default settings:** Keep `postgres:postgres`
   - **If you used different credentials:** Use `username:password`
4. Example (if you used different creds):
   ```
   DATABASE_URL=postgresql://myuser:mypassword@localhost:5432/student_feedback_db
   ```
5. **Save the file** (Ctrl+S)

### Test Connection
Open PowerShell in the project folder and run:
```powershell
python db_check_and_patch.py
```

**Expected output:**
```
✓ Connected to database successfully
✓ Created table: student
✓ Created table: course
✓ Created table: feedback
...
✓ Schema initialization complete!
```

**If you get an error:**
- ❌ `"Connection refused"` → PostgreSQL not running. Restart your computer or start PostgreSQL service
- ❌ `"password authentication failed"` → Wrong username/password in `.env`. Update and try again

---

## 📊 Step 3: Initialize Database Schema

This creates all the tables needed to store feedback data.

In PowerShell, from the project folder:
```powershell
python db_check_and_patch.py
```

**What it does:**
- ✓ Creates 7 database tables (student, course, feedback, sentiment, aspect, etc.)
- ✓ Adds 12+ indexes for fast queries
- ✓ Generates a detailed report: `db_patch_report.txt`

**Time:** ~10-30 seconds

---

## 📥 Step 4: Load Sample Data

This imports the NLPC-UOM student feedback dataset from HuggingFace.

In PowerShell, from the project folder:
```powershell
python bulk_load.py
```

**What it does:**
- ✓ Downloads the dataset from HuggingFace (first time only, ~50MB)
- ✓ Imports student, course, and feedback records
- ✓ Creates a log file: `inserted_ids.csv`

**Time:** ~3-5 minutes (depends on internet speed)

**Expected output:**
```
📊 Bulk Loading NLPC-UOM Dataset...
✓ Connected to database
✓ Loaded 2,000+ feedback records
✓ Created 200+ student records
✓ Created 50+ course records
✓ Log saved: inserted_ids.csv
```

---

## 🧠 Step 5: Populate Sentiment Analysis (Optional but Recommended)

This uses AI to classify the sentiment (positive/negative/neutral) of each feedback comment.

In PowerShell, from the project folder:
```powershell
python populate_sentiment.py
```

**What it does:**
- ✓ Analyzes feedback text using DistilBERT (a small ML model)
- ✓ Classifies sentiment as positive/negative/neutral
- ✓ Calculates confidence scores
- ✓ Creates a log file: `sentiment_populate_log.csv`

**Time:** ~2-5 minutes (depends on your computer)

**Note:** If you get a warning about downloading the model, that's normal - let it download.

---

## 🎯 Step 6: Launch the Application

Now you're ready to see the dashboard!

In PowerShell, from the project folder:
```powershell
python -m streamlit run app_streamlit.py
```

**What happens:**
1. A browser window opens automatically at `http://localhost:8502`
2. You see the **Student Feedback Analysis Dashboard**
3. Explore the pages:
   - 📊 **Dashboard** - Overall statistics and high-risk courses
   - 🎓 **Course Dashboard** - Sentiment analysis by course
   - ✏️ **Feedback Ops** - Add/Edit/Delete feedback
   - 🔧 **Admin Tools** - Run utilities from the UI
   - 🔍 **Custom Queries** - Write your own SQL queries

**To stop the app:** Press `Ctrl+C` in PowerShell

---

## 🐛 Troubleshooting

### Problem: "Connection refused" or "Cannot connect to database"
**Solution:**
1. Verify PostgreSQL is running:
   ```powershell
   psql -U postgres -c "SELECT 1"
   ```
2. If it fails, start PostgreSQL:
   - Windows: Press `Win+R`, type `services.msc`, find "PostgreSQL", right-click → Start
   - Or restart your computer

### Problem: "Module not found" or "pip install failed"
**Solution:**
```powershell
pip install -r requirements.txt --user
```

### Problem: "Port 8502 already in use"
**Solution:**
```powershell
# Kill the existing process
taskkill /F /IM python.exe
# Then restart the app
python -m streamlit run app_streamlit.py
```

### Problem: App shows "Database Setup Required" message
**Solution:**
- Check that Step 1-3 are complete
- Verify `.env` has correct credentials
- Try running `python db_check_and_patch.py` again
- Restart the app

---

## 📚 Project Structure

```
miniproject/
├── .env                           # Configuration (update with your DB credentials)
├── requirements.txt               # Python packages to install
├── app_streamlit.py              # Main dashboard application
├── crud.py                        # Database operations layer
├── db_check_and_patch.py         # Schema initialization script
├── bulk_load.py                   # Data import script
├── populate_sentiment.py          # ML sentiment analysis
├── create_tables.sql              # SQL schema definition
├── README.md                      # Project documentation
└── [log files generated at runtime]
```

---

## ✨ Quick Summary

| Step | Command | Time | Purpose |
|------|---------|------|---------|
| 1 | [Download PostgreSQL](https://www.postgresql.org/download/windows/) | 3-5 min | Install database |
| 2 | Edit `.env` file | 1 min | Set credentials |
| 3 | `python db_check_and_patch.py` | 1 min | Create schema |
| 4 | `python bulk_load.py` | 3-5 min | Load data |
| 5 | `python populate_sentiment.py` | 2-5 min | AI analysis (optional) |
| 6 | `python -m streamlit run app_streamlit.py` | N/A | View dashboard |

**Total setup time: ~15-20 minutes** (mostly waiting for data download)

---

## 🎉 You're Done!

Once everything is set up:
- ✅ Dashboard is live at http://localhost:8502
- ✅ Database has 2000+ feedback records
- ✅ All pages are functional
- ✅ You can run CRUD operations (add/edit/delete feedback)

**Next steps:**
- Explore the dashboard and understand the data
- Try creating custom queries
- Add your own feedback using the "Feedback Ops" page
- Read the full documentation in `README.md`

---

## 📞 Need Help?

1. **Check the logs:**
   - `db_patch_report.txt` - Database schema changes
   - `inserted_ids.csv` - Data import summary
   - `sentiment_populate_log.csv` - Sentiment analysis results

2. **Read the docs:**
   - `README.md` - Full project overview
   - `PROJECT_INDEX.md` - File descriptions
   - `START_HERE.md` - Quick start guide

3. **Common issues:**
   - Restart PowerShell and try again
   - Restart PostgreSQL service
   - Restart your computer (fixes 90% of database issues)

---

**Happy analyzing! 🚀📊**
