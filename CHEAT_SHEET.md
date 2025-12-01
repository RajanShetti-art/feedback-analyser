# 🎯 Setup Cheat Sheet

Copy & paste these commands directly into PowerShell:

---

## Option A: Fully Automated Setup Wizard

```powershell
python setup_wizard.py
```

**What it does:** Interactive guide through all 6 steps
**Best for:** First-time setup

---

## Option B: Manual Step-by-Step

### 1️⃣ Initialize Schema

```powershell
python db_check_and_patch.py
```

Creates all database tables. **Must run this first.**

### 2️⃣ Load Data (Optional)

```powershell
python bulk_load.py
```

Imports 2000+ feedback records from HuggingFace. **Takes 3-5 minutes.**

### 3️⃣ AI Sentiment Analysis (Optional)

```powershell
python populate_sentiment.py
```

Classifies feedback sentiment. **Takes 2-5 minutes.**

### 4️⃣ Launch Dashboard

```powershell
python -m streamlit run app_streamlit.py
```

Opens http://localhost:8502 automatically

---

## Option C: Just Launch the App

```powershell
python -m streamlit run app_streamlit.py
```

Shows UI with "Database Setup Required" message that guides you through setup.

---

## Troubleshooting Commands

### Check PostgreSQL is running

```powershell
psql -U postgres -c "SELECT 1"
```

Should return `1` if working

### Kill stuck processes

```powershell
taskkill /F /IM python.exe
```

### See Python packages

```powershell
pip list
```

### Reinstall requirements

```powershell
pip install -r requirements.txt --user
```

### View app logs

```powershell
# Terminal automatically shows logs
# Or check these files:
# - db_patch_report.txt (schema changes)
# - inserted_ids.csv (data import)
# - sentiment_populate_log.csv (sentiment analysis)
```

---

## ⚡ TL;DR - Fastest Setup

1. **Install PostgreSQL:** https://www.postgresql.org/download/windows/
2. **Run this:**

```powershell
python db_check_and_patch.py
python -m streamlit run app_streamlit.py
```

3. **Open:** http://localhost:8502

**Done! ✅**

---

## 🔍 What Each File Does

| File                    | Command                                    | Purpose                               |
| ----------------------- | ------------------------------------------ | ------------------------------------- |
| `setup_wizard.py`       | `python setup_wizard.py`                   | Interactive setup guide (recommended) |
| `db_check_and_patch.py` | `python db_check_and_patch.py`             | Create database schema                |
| `bulk_load.py`          | `python bulk_load.py`                      | Load sample data                      |
| `populate_sentiment.py` | `python populate_sentiment.py`             | ML sentiment analysis                 |
| `app_streamlit.py`      | `python -m streamlit run app_streamlit.py` | Launch dashboard                      |

---

## 📍 After Setup

You should be able to:

- ✅ See Dashboard with stats
- ✅ View Course Dashboard
- ✅ Add/Edit/Delete Feedback
- ✅ Run Admin Tools
- ✅ Execute Custom Queries

All at: **http://localhost:8502**

---

## 🆘 Can't Get It Working?

1. Restart PowerShell
2. Restart PostgreSQL (Services → PostgreSQL → Restart)
3. Restart your computer
4. See full docs: `SETUP_STEPS.md`

---

**Created:** November 30, 2025
**Project:** Student Feedback Analysis System
**Status:** Ready to Deploy 🚀
