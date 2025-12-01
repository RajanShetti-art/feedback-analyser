# 🎬 SETUP INSTRUCTIONS - Step-by-Step Visual Guide

## 📍 Current Status

- ✅ App is running at **http://localhost:8501**
- ✅ All code files are ready
- ⏳ PostgreSQL needs to be installed
- ⏳ Database needs to be initialized

---

## 🎯 What to Do NOW

### **STEP 1: Install PostgreSQL** (5 minutes)

1. **Open your browser** and go to:
   https://www.postgresql.org/download/windows/

2. **Download the installer** (latest version)

3. **Run the installer** and when asked:

   - **Username:** postgres (default)
   - **Password:** postgres (or remember what you set)
   - **Port:** 5432 (default - DON'T CHANGE THIS)
   - Click through and finish installation

4. **Restart your computer** (important!)

5. **Verify it worked** - Open PowerShell and type:
   ```powershell
   psql --version
   ```
   Should show version number (like `psql (PostgreSQL) 16.1`)

---

### **STEP 2: Copy These Commands & Run Them** (20 minutes)

Open **PowerShell** and navigate to your project folder:

```powershell
cd C:\Users\rajan\OneDrive\Desktop\miniproject
```

Then run these commands ONE BY ONE:

#### **Option A: Automatic Setup (Easiest)**

```powershell
python setup_wizard.py
```

This is interactive - it will ask you questions and guide you through everything.

#### **Option B: Manual Commands**

**Initialize Database:**

```powershell
python db_check_and_patch.py
```

⏱️ Takes ~30 seconds  
✅ Creates all database tables

**Load Data (Optional):**

```powershell
python bulk_load.py
```

⏱️ Takes ~3-5 minutes  
✅ Imports 2000+ feedback records

**Analyze Sentiment (Optional):**

```powershell
python populate_sentiment.py
```

⏱️ Takes ~2-5 minutes  
✅ AI classification of feedback

**Launch Dashboard:**

```powershell
python -m streamlit run app_streamlit.py
```

✅ Opens browser at http://localhost:8501

---

## 📝 What Each Command Does (Visual)

```
STEP 1: python db_check_and_patch.py
│
├─ Connects to PostgreSQL
├─ Creates 7 tables
├─ Adds 12+ indexes
├─ Generates db_patch_report.txt
└─ ✅ DONE - You have a database!

   ↓

STEP 2: python bulk_load.py
│
├─ Downloads dataset from HuggingFace
├─ Creates 200+ student records
├─ Creates 50+ course records
├─ Imports 2000+ feedback records
├─ Generates inserted_ids.csv
└─ ✅ DONE - Database has data!

   ↓

STEP 3: python populate_sentiment.py
│
├─ Downloads AI model (DistilBERT)
├─ Analyzes each feedback comment
├─ Classifies as: positive/negative/neutral
├─ Calculates confidence scores
├─ Generates sentiment_populate_log.csv
└─ ✅ DONE - Sentiment analysis ready!

   ↓

STEP 4: python -m streamlit run app_streamlit.py
│
├─ Starts web server on port 8501
├─ Opens browser automatically
├─ Shows dashboard with data
└─ ✅ DONE - Dashboard is live!
```

---

## 🌐 Dashboard Preview

Once running at http://localhost:8501, you'll see:

### Left Sidebar (Navigation)

```
📚 Navigation
━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Dashboard           ← You are here
🎓 Course Dashboard
✏️  Feedback Ops
🔧 Admin Tools
🔍 Custom Queries

━━━━━━━━━━━━━━━━━━━━━━━━━
ℹ️  About
Student Feedback Analysis...
```

### Main Content Area

```
┌─────────────────────────────────────────┐
│ 📊 Dashboard                            │
├─────────────────────────────────────────┤
│                                         │
│ ┌─────────┬─────────┬─────────┬────────┤
│ │ Courses │ Students│ Feedback│Sentiment│
│ │   150   │  3,000  │ 5,000   │  4.2/5 │
│ └─────────┴─────────┴─────────┴────────┘
│                                         │
│ ⚠️  High-Risk Courses (>25% negative)   │
│ ┌─────────────────────────────────────┐ │
│ │ Course | Negative % | Red Alert    │ │
│ │ CS101  |    42%     | ⚠️  ALERT    │ │
│ │ MATH205|    38%     | ⚠️  ALERT    │ │
│ └─────────────────────────────────────┘ │
│                                         │
│ 📝 Recent Activity                      │
│ • New feedback from Student 1          │
│ • Course CS101 risk detected           │
│ • Sentiment analysis completed         │
│                                         │
└─────────────────────────────────────────┘
```

---

## ⚡ Quick Reference

| Command                                    | Time     | What It Does           |
| ------------------------------------------ | -------- | ---------------------- |
| `python setup_wizard.py`                   | 5-20 min | Full interactive setup |
| `python db_check_and_patch.py`             | 30 sec   | Create database schema |
| `python bulk_load.py`                      | 3-5 min  | Load 2000+ records     |
| `python populate_sentiment.py`             | 2-5 min  | AI sentiment analysis  |
| `python -m streamlit run app_streamlit.py` | N/A      | Launch dashboard       |

---

## 🆘 If Something Goes Wrong

### Error: "Connection refused" / PostgreSQL not running

```
🔧 FIX:
1. Press Win+R
2. Type: services.msc
3. Find: PostgreSQL
4. Right-click → Start
5. Try again
```

### Error: "Module not found"

```
🔧 FIX:
pip install -r requirements.txt --user
```

### Error: "Port already in use"

```
🔧 FIX:
taskkill /F /IM python.exe
# Then run the app again
```

### App shows "Database Setup Required"

```
🔧 FIX:
1. Run: python db_check_and_patch.py
2. Restart the app
3. Refresh browser
```

---

## 📊 File Outputs You'll See

After running commands, you'll get these files in your project folder:

```
✅ db_patch_report.txt
   └─ Shows what tables/indexes were created

✅ inserted_ids.csv
   └─ Log of all imported records

✅ sentiment_populate_log.csv
   └─ Sentiment analysis results
```

**Always check these files if something doesn't work!**

---

## 🎯 Success Checklist

After setup, you should be able to:

- [ ] Open http://localhost:8501 and see the dashboard
- [ ] Click on different pages in the sidebar
- [ ] See course statistics and charts
- [ ] Add new feedback (Feedback Ops page)
- [ ] View sentiment analysis results
- [ ] Run admin tools from the UI
- [ ] Write custom SQL queries

If all boxes checked ✅ - **Setup is complete!**

---

## 📚 For More Info

| Want to know   | Read this file     |
| -------------- | ------------------ |
| Quick overview | `QUICK_START.md`   |
| All commands   | `CHEAT_SHEET.md`   |
| Detailed steps | `SETUP_STEPS.md`   |
| Project info   | `README.md`        |
| File breakdown | `PROJECT_INDEX.md` |
| Current status | `SETUP_STATUS.md`  |

---

## 🚀 YOU'RE READY!

**Current Status:**

- ✅ Dashboard UI is ready
- ✅ All code is ready
- ⏳ Just need PostgreSQL + database setup

**Next Action:** Install PostgreSQL, then run the setup wizard!

```powershell
python setup_wizard.py
```

**That's it! Happy analyzing! 📊✨**

---

_Last Updated: November 30, 2025_  
_Project: Student Feedback Analysis System_  
_Status: Ready for Setup 🎬_
