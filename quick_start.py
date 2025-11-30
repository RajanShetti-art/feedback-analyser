#!/usr/bin/env python
"""
quick_start.py - Interactive setup wizard for Student Feedback Analysis System

Guides users through:
1. Environment setup
2. Database connection test
3. Schema initialization
4. Dataset loading
5. Dashboard launch
"""

import os
import sys
import subprocess
from pathlib import Path

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def print_success(text):
    print(f"✓ {text}")

def print_warning(text):
    print(f"⚠ {text}")

def print_error(text):
    print(f"✗ {text}")

def print_info(text):
    print(f"ℹ {text}")

def check_env_file():
    """Check if .env file exists."""
    if os.path.exists('.env'):
        print_success(".env file found")
        return True
    elif os.path.exists('.env.example'):
        print_warning(".env file not found, but .env.example exists")
        response = input("Create .env from .env.example? (y/n): ").strip().lower()
        if response == 'y':
            import shutil
            shutil.copy('.env.example', '.env')
            print_success(".env created from template")
            print_warning("Please edit .env with your database credentials")
            response = input("Open .env now? (y/n): ").strip().lower()
            if response == 'y':
                os.system('notepad .env' if sys.platform == 'win32' else 'nano .env')
            return True
        return False
    else:
        print_error(".env.example not found. Are you in the project directory?")
        return False

def check_python_dependencies():
    """Check if required Python packages are installed."""
    required = ['psycopg2', 'sqlalchemy', 'streamlit', 'pandas']
    missing = []
    
    for package in required:
        try:
            __import__(package)
            print_success(f"{package} installed")
        except ImportError:
            missing.append(package)
    
    if missing:
        print_warning(f"Missing packages: {', '.join(missing)}")
        response = input("Install missing packages? (y/n): ").strip().lower()
        if response == 'y':
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
            return True
        return False
    
    return True

def test_database_connection():
    """Test PostgreSQL connection."""
    print_info("Testing database connection...")
    
    try:
        import psycopg2
        from dotenv import load_dotenv
        
        load_dotenv()
        db_url = os.getenv('DATABASE_URL')
        
        if not db_url:
            print_error("DATABASE_URL not set in .env")
            return False
        
        # Parse connection string
        import re
        match = re.match(r'postgresql://(.+):(.+)@(.+):(\d+)/(.+)', db_url)
        if not match:
            print_error("Invalid DATABASE_URL format")
            return False
        
        user, password, host, port, database = match.groups()
        
        # Try connection
        conn = psycopg2.connect(
            user=user,
            password=password,
            host=host,
            port=port,
            database=database,
            connect_timeout=5
        )
        conn.close()
        
        print_success("Database connection successful!")
        return True
    
    except Exception as e:
        print_error(f"Database connection failed: {str(e)}")
        print_info("Make sure PostgreSQL is running and DATABASE_URL is correct in .env")
        return False

def initialize_schema():
    """Run db_check_and_patch.py."""
    print_info("Initializing database schema...")
    
    if not os.path.exists('db_check_and_patch.py'):
        print_error("db_check_and_patch.py not found")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, 'db_check_and_patch.py'],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print_success("Schema initialized successfully")
            if os.path.exists('db_patch_report.txt'):
                with open('db_patch_report.txt', 'r') as f:
                    print("\nSchema Report:")
                    print(f.read())
            return True
        else:
            print_error(f"Schema initialization failed: {result.stderr}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def load_dataset():
    """Run bulk_load.py."""
    response = input("\nLoad dataset from Hugging Face? (this takes 5-10 minutes) (y/n): ").strip().lower()
    
    if response != 'y':
        return True
    
    print_info("Loading dataset...")
    
    if not os.path.exists('bulk_load.py'):
        print_error("bulk_load.py not found")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, 'bulk_load.py'],
            capture_output=False,  # Show live output
            text=True,
            timeout=600
        )
        
        if result.returncode == 0:
            print_success("Dataset loaded successfully")
            if os.path.exists('inserted_ids.csv'):
                print_info("Check inserted_ids.csv for details")
            return True
        else:
            print_error("Dataset loading failed")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def populate_sentiment():
    """Run populate_sentiment.py."""
    response = input("\nPopulate sentiment for feedback? (y/n): ").strip().lower()
    
    if response != 'y':
        return True
    
    print_info("Populating sentiment records...")
    
    if not os.path.exists('populate_sentiment.py'):
        print_error("populate_sentiment.py not found")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, 'populate_sentiment.py'],
            capture_output=False,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            print_success("Sentiment population completed")
            if os.path.exists('sentiment_populate_log.csv'):
                print_info("Check sentiment_populate_log.csv for details")
            return True
        else:
            print_error("Sentiment population failed")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def launch_dashboard():
    """Launch Streamlit dashboard."""
    response = input("\nLaunch Streamlit dashboard? (y/n): ").strip().lower()
    
    if response != 'y':
        print_info("To launch later, run: streamlit run app_streamlit.py")
        return True
    
    if not os.path.exists('app_streamlit.py'):
        print_error("app_streamlit.py not found")
        return False
    
    print_success("Launching dashboard at http://localhost:8501")
    print_info("Press Ctrl+C to stop")
    
    try:
        subprocess.run([sys.executable, '-m', 'streamlit', 'run', 'app_streamlit.py'])
        return True
    except KeyboardInterrupt:
        print_info("Dashboard stopped")
        return True
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def main():
    """Run interactive setup wizard."""
    
    # Check if in project directory
    if not os.path.exists('README.md') or not os.path.exists('requirements.txt'):
        print_error("Please run this script from the project root directory")
        sys.exit(1)
    
    print_header("STUDENT FEEDBACK ANALYSIS SYSTEM - Quick Start")
    
    # Step 1: Check environment
    print_header("Step 1: Environment Setup")
    if not check_env_file():
        print_error("Cannot proceed without .env file")
        sys.exit(1)
    
    # Step 2: Check dependencies
    print_header("Step 2: Python Dependencies")
    if not check_python_dependencies():
        print_warning("Some dependencies missing. Trying to continue...")
    
    # Step 3: Test database
    print_header("Step 3: Database Connection")
    if not test_database_connection():
        print_error("Cannot connect to database")
        sys.exit(1)
    
    # Step 4: Initialize schema
    print_header("Step 4: Database Schema")
    if not initialize_schema():
        print_error("Cannot initialize schema")
        sys.exit(1)
    
    # Step 5: Load dataset
    print_header("Step 5: Load Dataset")
    load_dataset()
    
    # Step 6: Populate sentiment
    print_header("Step 6: Sentiment Population")
    populate_sentiment()
    
    # Step 7: Launch dashboard
    print_header("Step 7: Dashboard")
    launch_dashboard()
    
    # Summary
    print_header("Setup Complete! 🎉")
    print_success("System ready to use")
    print_info("Next steps:")
    print_info("- Visit http://localhost:8501 to view dashboard")
    print_info("- Check README.md for documentation")
    print_info("- Check SETUP_GUIDE.md for detailed instructions")

if __name__ == '__main__':
    main()
