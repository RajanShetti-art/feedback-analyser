# ⚡ Quick Setup - 6 Steps to Launch

## 🎯 What You Need to Do

This is the absolute minimum to get the app running:

---

### ✅ STEP 1: Install PostgreSQL (First Time Only)
**Download & Install:**
- Go to: https://www.postgresql.org/download/windows/
- Download the installer
- Run it and remember the password
- **Port: 5432** (keep default)

**Verify Installation:**
```powershell
psql --version
```
Should show: `psql (PostgreSQL) 16.x` or similar

---

### ✅ STEP 2: Configure Database (Already Done!)
**The .env file is already set up with:**
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/student_feedback_db
```

**If you used different PostgreSQL credentials, edit `.env` and change `postgres:postgres` to your username:password**

---

### ✅ STEP 3: Create Database Schema (Run This)
Open PowerShell in your project folder:
```powershell
python db_check_and_patch.py
```

**What it does:** Creates all database tables
**Time:** ~30 seconds

---

### ✅ STEP 4: Load Sample Data (Run This - Optional)
```powershell
python bulk_load.py
```

**What it does:** Imports 2000+ student feedback records
**Time:** ~3-5 minutes

---

### ✅ STEP 5: Populate Sentiment (Run This - Optional)
```powershell
python populate_sentiment.py
```

**What it does:** AI analysis of feedback sentiment
**Time:** ~2-5 minutes

---

### ✅ STEP 6: Launch Dashboard (Run This)
```powershell
python -m streamlit run app_streamlit.py
```

**Browser opens at:** http://localhost:8502

---

## 🤖 OR: Use the Setup Wizard (Automatic)
If you want a step-by-step interactive guide:
```powershell
python setup_wizard.py
```

This will walk you through everything automatically!

---

## 📊 Current Status

| Component | Status | Action |
|-----------|--------|--------|
| Python | ✅ Installed | - |
| Streamlit | ✅ Installed | - |
| .env file | ✅ Created | - |
| PostgreSQL | ⏳ Check Step 1 | Install if needed |
| Database Schema | ⏳ Run Step 3 | Execute db_check_and_patch.py |
| Sample Data | ⏳ Optional | Run bulk_load.py |
| Sentiment Analysis | ⏳ Optional | Run populate_sentiment.py |
| Dashboard | ✅ Ready | Run app_streamlit.py |

---

## 🚀 Fastest Path (5 minutes)

If PostgreSQL is already installed:
```powershell
python db_check_and_patch.py
python -m streamlit run app_streamlit.py
```

Then visit: http://localhost:8502

---

## 💡 Most Common Issues

| Issue | Solution |
|-------|----------|
| "Connection refused" | PostgreSQL not running. Install or restart it |
| "Password auth failed" | Wrong credentials in `.env`. Update and try again |
| "Module not found" | Run `pip install -r requirements.txt` |
| "Port already in use" | Kill Python: `taskkill /F /IM python.exe` |

---

## 📁 Files You'll Interact With

| File | When | Action |
|------|------|--------|
| `.env` | Setup | Edit with your DB credentials |
| `db_check_and_patch.py` | Setup | Run to create schema |
| `bulk_load.py` | Setup (optional) | Run to load data |
| `populate_sentiment.py` | Setup (optional) | Run for ML analysis |
| `app_streamlit.py` | Always | Run to launch dashboard |

---

## ✨ You're All Set!

Everything is ready to go. Just:
1. Install PostgreSQL
2. Run the scripts above
3. Open http://localhost:8502

That's it! 🎉

---

**For detailed instructions:** See SETUP_STEPS.md
