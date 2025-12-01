#!/usr/bin/env python3
"""
setup_wizard.py

Interactive setup wizard to configure the project.
Guides you through each step of the setup process.
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def print_header(text):
    """Print a styled header."""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60 + "\n")

def print_step(step_num, text):
    """Print a step."""
    print(f"📍 Step {step_num}: {text}")
    print("-" * 60)

def check_file_exists(filepath):
    """Check if a file exists."""
    return Path(filepath).exists()

def print_success(text):
    """Print success message."""
    print(f"✅ {text}")

def print_error(text):
    """Print error message."""
    print(f"❌ {text}")

def print_warning(text):
    """Print warning message."""
    print(f"⚠️  {text}")

def print_info(text):
    """Print info message."""
    print(f"ℹ️  {text}")

def pause():
    """Pause and wait for user input."""
    input("\n▶️  Press Enter to continue...")

def step_1_postgresql():
    """Step 1: Check PostgreSQL installation."""
    print_step(1, "PostgreSQL Installation Check")
    print("PostgreSQL is required to store all feedback data.\n")
    
    try:
        result = subprocess.run(["psql", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            print_success(f"PostgreSQL is installed: {result.stdout.strip()}")
            return True
        else:
            print_error("PostgreSQL found but version check failed")
            return False
    except FileNotFoundError:
        print_error("PostgreSQL is not installed or not in PATH")
        print("""
To install PostgreSQL:
1. Go to https://www.postgresql.org/download/windows/
2. Download the Windows installer (latest version)
3. Run the installer with these settings:
   - Username: postgres (default)
   - Password: postgres (or your choice - remember it!)
   - Port: 5432 (default)
4. After installation, restart your computer
5. Run this script again

Once installed, you should be able to run: psql --version
        """)
        return False

def step_2_env_config():
    """Step 2: Configure .env file."""
    print_step(2, "Database Credentials Configuration")
    
    env_file = ".env"
    if not check_file_exists(env_file):
        print_error(".env file not found!")
        return False
    
    print_success(".env file found")
    print("\nLet's configure your database connection:\n")
    
    # Read current .env
    with open(env_file, 'r') as f:
        env_content = f.read()
    
    # Show current config
    print("Current DATABASE_URL setting:")
    for line in env_content.split('\n'):
        if 'DATABASE_URL' in line:
            print(f"  {line}")
            break
    
    print("\nDefault PostgreSQL credentials:")
    print("  Username: postgres")
    print("  Password: postgres")
    print("  Host: localhost")
    print("  Port: 5432")
    
    use_default = input("\nUse default PostgreSQL credentials? (y/n): ").strip().lower()
    
    if use_default != 'y':
        username = input("PostgreSQL username: ").strip() or "postgres"
        password = input("PostgreSQL password: ").strip() or "postgres"
        host = input("PostgreSQL host (default: localhost): ").strip() or "localhost"
        port = input("PostgreSQL port (default: 5432): ").strip() or "5432"
        dbname = input("Database name (default: student_feedback_db): ").strip() or "student_feedback_db"
        
        new_url = f"postgresql://{username}:{password}@{host}:{port}/{dbname}"
    else:
        new_url = "postgresql://postgres:postgres@localhost:5432/student_feedback_db"
    
    # Update .env file
    updated_content = env_content.replace(
        "DATABASE_URL=postgresql://user:password@localhost:5432/student_feedback_db",
        f"DATABASE_URL={new_url}"
    )
    
    # Handle if already updated
    if "DATABASE_URL=" not in env_content:
        print_warning("DATABASE_URL line not found in original format")
        return False
    
    with open(env_file, 'w') as f:
        f.write(updated_content)
    
    print_success("✅ .env file updated!")
    print(f"Database URL: {new_url}")
    
    return True

def step_3_schema():
    """Step 3: Initialize database schema."""
    print_step(3, "Database Schema Initialization")
    
    print("This will create all necessary tables in PostgreSQL.\n")
    print("Running: python db_check_and_patch.py\n")
    
    try:
        result = subprocess.run(
            [sys.executable, "db_check_and_patch.py"],
            capture_output=False,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print_success("Schema initialization completed!")
            print("\nCheck db_patch_report.txt for detailed changes")
            return True
        else:
            print_error("Schema initialization failed")
            print("Check the error messages above for details")
            return False
    except subprocess.TimeoutExpired:
        print_error("Schema initialization timed out")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False

def step_4_data():
    """Step 4: Load sample data."""
    print_step(4, "Load Sample Data from HuggingFace")
    
    print("This will load 2000+ student feedback records.")
    print("This may take 3-5 minutes depending on internet speed.\n")
    
    confirm = input("Continue with data loading? (y/n): ").strip().lower()
    if confirm != 'y':
        print_warning("Skipping data load")
        return True
    
    print("\nRunning: python bulk_load.py\n")
    
    try:
        result = subprocess.run(
            [sys.executable, "bulk_load.py"],
            capture_output=False,
            text=True,
            timeout=600  # 10 minutes
        )
        
        if result.returncode == 0:
            print_success("Data loading completed!")
            print("Check inserted_ids.csv for import summary")
            return True
        else:
            print_error("Data loading failed")
            return False
    except subprocess.TimeoutExpired:
        print_error("Data loading timed out")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False

def step_5_sentiment():
    """Step 5: Populate sentiment analysis."""
    print_step(5, "AI Sentiment Analysis (Optional)")
    
    print("This analyzes feedback sentiment using Machine Learning.")
    print("Time: 2-5 minutes\n")
    
    confirm = input("Run sentiment analysis? (y/n): ").strip().lower()
    if confirm != 'y':
        print_warning("Skipping sentiment analysis (you can run it later)")
        return True
    
    print("\nRunning: python populate_sentiment.py\n")
    
    try:
        result = subprocess.run(
            [sys.executable, "populate_sentiment.py"],
            capture_output=False,
            text=True,
            timeout=600  # 10 minutes
        )
        
        if result.returncode == 0:
            print_success("Sentiment analysis completed!")
            print("Check sentiment_populate_log.csv for details")
            return True
        else:
            print_error("Sentiment analysis failed")
            return False
    except subprocess.TimeoutExpired:
        print_error("Sentiment analysis timed out")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False

def step_6_launch():
    """Step 6: Launch the app."""
    print_step(6, "Launch Dashboard Application")
    
    print("All setup steps are complete!")
    print("\nTo launch the dashboard, run:\n")
    print("  python -m streamlit run app_streamlit.py\n")
    print("The app will open at http://localhost:8502\n")
    
    confirm = input("Launch the app now? (y/n): ").strip().lower()
    if confirm == 'y':
        print("\nStarting Streamlit...\n")
        try:
            subprocess.run([sys.executable, "-m", "streamlit", "run", "app_streamlit.py"])
        except Exception as e:
            print_error(f"Failed to launch app: {e}")
            return False
    
    return True

def main():
    """Main setup wizard."""
    print_header("🚀 Student Feedback Analysis System - Setup Wizard")
    
    print("""
This wizard will guide you through setting up the entire project.
It includes:
  1. PostgreSQL verification
  2. Database credentials configuration
  3. Schema initialization
  4. Data loading
  5. Sentiment analysis
  6. Dashboard launch

Let's get started!\n
    """)
    
    pause()
    
    # Step 1: PostgreSQL
    if not step_1_postgresql():
        print_error("Please install PostgreSQL and try again")
        sys.exit(1)
    pause()
    
    # Step 2: .env configuration
    if not step_2_env_config():
        print_error("Failed to configure .env file")
        sys.exit(1)
    pause()
    
    # Step 3: Schema
    if not step_3_schema():
        print_error("Failed to initialize schema")
        sys.exit(1)
    pause()
    
    # Step 4: Data
    if not step_4_data():
        print_warning("Data loading failed, but you can try again later")
    pause()
    
    # Step 5: Sentiment
    if not step_5_sentiment():
        print_warning("Sentiment analysis failed, but you can try again later")
    pause()
    
    # Step 6: Launch
    step_6_launch()
    
    print_header("✨ Setup Complete!")
    print("""
All steps completed successfully!

Your database is now ready to use. You can:
  - View the dashboard at http://localhost:8502
  - Add/edit/delete feedback
  - Run custom SQL queries
  - Run admin tools from the UI

For more information, see:
  - README.md - Full project documentation
  - SETUP_GUIDE.md - Detailed setup instructions
  - PROJECT_INDEX.md - File descriptions

Happy analyzing! 📊
    """)

if __name__ == '__main__':
    main()
