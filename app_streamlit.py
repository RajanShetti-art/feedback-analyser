"""
app_streamlit.py

Streamlit web UI for Student Feedback Analysis System.
- Dashboard with counts, pie charts, recent issues
- Course Dashboard with sentiment trend, aspect heatmap, top quotes
- Feedback Operations (Insert, Update, Delete using CRUD only)
- Admin Tools (bulk_load, populate_sentiment, db_check_and_patch)
- Custom Queries (read-only SELECT validator)
- All writes go through CRUD functions only
"""

import os
import sys
import subprocess
import logging
from datetime import datetime, timedelta
from typing import Optional

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv
from sqlalchemy import text, func

# Import CRUD and DB Config
sys.path.insert(0, os.path.dirname(__file__))
from db_config import get_database, DB_TYPE

# Load environment
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# Streamlit Configuration
# ============================================================================

st.set_page_config(
    page_title="Student Feedback Analysis System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main { padding-top: 2rem; }
    .metric { text-align: center; }
    .danger { color: #ff4b4b; }
    .success { color: #09ab3b; }
    </style>
    """, unsafe_allow_html=True)


# ============================================================================
# Session State & Cache
# ============================================================================

@st.cache_resource
def get_crud():
    try:
        return get_database()
    except ConnectionError as e:
        return None  # Return None to signal database unavailable


def show_setup_required():
    """Show setup instructions when database is unavailable."""
    st.warning("🔧 **Database Setup Required**")
    st.markdown("""
    The application needs PostgreSQL to be configured and running. Here's what to do:
    
    ### Step 1: Install PostgreSQL
    - Download from [postgresql.org](https://www.postgresql.org/download/)
    - Install with default settings (username: `postgres`, password: `postgres`)
    - Ensure it's running
    
    ### Step 2: Verify .env Configuration
    - The `.env` file has been created in your project folder
    - Default config: `postgresql://postgres:postgres@localhost:5432/student_feedback_db`
    - Update if your PostgreSQL credentials are different
    
    ### Step 3: Initialize Database
    Open terminal and run:
    ```bash
    python db_check_and_patch.py
    ```
    This creates the database schema and tables.
    
    ### Step 4: Load Data
    ```bash
    python bulk_load.py
    ```
    This loads the NLPC-UOM student feedback dataset from HuggingFace.
    
    ### Step 5: Restart App
    Refresh this page to see the dashboard with data!
    
    ---
    **Need help?** Check the README.md or SETUP_GUIDE.md files in your project folder.
    """)


# ============================================================================
# Page: Dashboard
# ============================================================================

def page_dashboard():
    st.title("📊 Dashboard")
    
    crud = get_crud()
    
    if crud is None:
        show_setup_required()
        return
    
    try:
        # Get overall statistics from database
        try:
            # Query actual statistics
            stats = {
                'total_courses': 0,
                'total_students': 0,
                'total_feedback': 0,
                'avg_sentiment': 0
            }
            
            # Simplified approach - just show what we can query
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                try:
                    total_courses = crud.session.execute(text("SELECT COUNT(*) FROM course")).scalar()
                    st.metric("Total Courses", total_courses)
                except:
                    st.metric("Total Courses", "—")
                    
            with col2:
                try:
                    total_students = crud.session.execute(text("SELECT COUNT(*) FROM student")).scalar()
                    st.metric("Total Students", total_students)
                except:
                    st.metric("Total Students", "—")
                    
            with col3:
                try:
                    total_feedback = crud.session.execute(text("SELECT COUNT(*) FROM feedback")).scalar()
                    st.metric("Total Feedback", total_feedback)
                except:
                    st.metric("Total Feedback", "—")
                    
            with col4:
                try:
                    avg_sentiment = crud.session.execute(text("SELECT AVG(confidence) FROM sentiment")).scalar()
                    if avg_sentiment:
                        st.metric("Avg Sentiment Confidence", f"{avg_sentiment:.2f}")
                    else:
                        st.metric("Avg Sentiment Confidence", "—")
                except:
                    st.metric("Avg Sentiment Confidence", "—")
        except Exception as e:
            st.warning(f"Could not load statistics: {e}")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Courses", "—")
            with col2:
                st.metric("Total Students", "—")
            with col3:
                st.metric("Total Feedback", "—")
            with col4:
                st.metric("Average Sentiment", "—")
        
        st.divider()
        
        # High-risk courses alert
        st.subheader("⚠️ High-Risk Courses (>25% negative)")
        high_risk = crud.find_high_risk_courses(threshold=0.25, days=14)
        
        if high_risk['success'] and high_risk['data']:
            df_risk = pd.DataFrame(high_risk['data'])
            st.dataframe(df_risk, use_container_width=True)
            
            # Chart
            fig = px.bar(
                df_risk,
                x='course_name',
                y='negative_percentage',
                title='Negative Feedback % by Course',
                color='negative_percentage',
                color_continuous_scale='Reds'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("✓ No high-risk courses detected")
        
        st.divider()
        
        # Recent feedback activity
        st.subheader("📝 Recent Activity")
        try:
            from sqlalchemy import text, desc
            # Get recent feedback with sentiment
            recent = crud.session.execute(text("""
                SELECT f.feedback_id, f.comment, f.feedback_date, s.sentiment_label, c.course_name
                FROM feedback f
                LEFT JOIN sentiment s ON f.feedback_id = s.feedback_id
                LEFT JOIN course c ON f.course_id = c.course_id
                ORDER BY f.feedback_date DESC
                LIMIT 5
            """)).fetchall()
            
            if recent:
                for row in recent:
                    feedback_id, comment, date, sentiment, course = row
                    sentiment_color = "🟢" if sentiment == "positive" else "🔴" if sentiment == "negative" else "🟡"
                    st.write(f"{sentiment_color} **{course}** - {date}")
                    st.write(f"> {comment[:150]}...")
                    st.divider()
            else:
                st.info("No feedback entries yet")
        except Exception as e:
            st.warning(f"Could not load recent activity: {str(e)[:50]}")
        
    except Exception as e:
        st.error(f"Error loading dashboard: {str(e)}")
    
    finally:
        crud.close()


# ============================================================================
# Page: Course Dashboard
# ============================================================================

def page_course_dashboard():
    st.title("🎓 Course Dashboard")
    
    crud = get_crud()
    
    if crud is None:
        show_setup_required()
        return
    
    try:
        # Course selector
        course_id = st.number_input("Select Course ID", min_value=1, value=1)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📈 Sentiment Summary")
            sentiment_data = crud.sentiment_summary(course_id)
            if sentiment_data['success']:
                data = sentiment_data['data']
                fig = px.pie(
                    names=list(data.keys()),
                    values=list(data.values()),
                    title='Feedback Sentiment Distribution'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Stats
                total = sum(data.values())
                if total > 0:
                    st.metric("Total Feedback", total)
                    st.metric("Positive %", f"{data.get('positive', 0) / total * 100:.1f}%")
                    st.metric("Negative %", f"{data.get('negative', 0) / total * 100:.1f}%")
            else:
                st.warning(sentiment_data['message'])
        
        with col2:
            st.subheader("🏷️ Aspect Analysis")
            aspect_data = crud.get_aspect_counts(course_id)
            if aspect_data['success']:
                data = aspect_data['data']
                if data:
                    fig = px.bar(
                        x=list(data.keys()),
                        y=list(data.values()),
                        title='Aspect Categories',
                        labels={'x': 'Category', 'y': 'Count'}
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No aspect data available")
            else:
                st.warning(aspect_data['message'])
        
        st.divider()
        
        # Sentiment trend
        st.subheader("📊 Sentiment Trend (Last 30 Days)")
        trend_data = crud.sentiment_trend(course_id, days=30)
        if trend_data['success'] and trend_data['data']:
            df_trend = pd.DataFrame(trend_data['data'])
            fig = px.line(
                df_trend,
                x='date',
                y=['positive', 'negative', 'neutral'],
                title='Sentiment Over Time',
                markers=True
            )
            st.plotly_chart(fig, use_container_width=True)
        
        st.divider()
        
        # Top positive and negative quotes
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("👍 Top Positive Quotes")
            pos_quotes = crud.get_top_quotes(course_id, sentiment='positive', limit=3)
            if pos_quotes['success']:
                for quote in pos_quotes['data']:
                    st.success(f"💬 {quote}")
            else:
                st.info("No positive feedback available")
        
        with col2:
            st.subheader("👎 Top Negative Quotes")
            neg_quotes = crud.get_top_quotes(course_id, sentiment='negative', limit=3)
            if neg_quotes['success']:
                for quote in neg_quotes['data']:
                    st.error(f"💬 {quote}")
            else:
                st.info("No negative feedback available")
        
        st.divider()
        
        # All feedback for this course
        st.subheader("📋 All Feedback for Course")
        feedback_data = crud.get_feedback_by_course(course_id, limit=20)
        if feedback_data['success'] and feedback_data['data']:
            df = pd.DataFrame(feedback_data['data'])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No feedback found for this course")
    
    except Exception as e:
        st.error(f"Error loading course dashboard: {str(e)}")
    
    finally:
        crud.close()


# ============================================================================
# Page: Feedback Operations
# ============================================================================

def page_feedback_operations():
    st.title("✏️ Feedback Operations")
    
    crud = get_crud()
    
    if crud is None:
        show_setup_required()
        return
    
    try:
        operation = st.radio("Select Operation", ["Insert", "Update", "Delete"])
        
        if operation == "Insert":
            st.subheader("➕ Insert New Feedback")
            
            col1, col2 = st.columns(2)
            with col1:
                student_id = st.number_input("Student ID", min_value=1, value=1)
            with col2:
                course_id = st.number_input("Course ID", min_value=1, value=1)
            
            comment = st.text_area("Feedback Comment", placeholder="Enter your feedback here...")
            
            if st.button("Insert Feedback", type="primary"):
                if comment:
                    result = crud.insert_feedback(student_id, course_id, comment)
                    if result['success']:
                        st.success(f"✓ {result['message']}")
                        st.balloons()
                    else:
                        st.error(f"✗ {result['message']}")
                else:
                    st.warning("Please enter a comment")
        
        elif operation == "Update":
            st.subheader("🔄 Update Feedback")
            
            feedback_id = st.number_input("Feedback ID", min_value=1, value=1)
            new_comment = st.text_area("New Comment", placeholder="Enter updated feedback...")
            
            if st.button("Update Feedback", type="primary"):
                if new_comment:
                    result = crud.update_feedback(feedback_id, new_comment)
                    if result['success']:
                        st.success(f"✓ {result['message']}")
                    else:
                        st.error(f"✗ {result['message']}")
                else:
                    st.warning("Please enter a comment")
        
        elif operation == "Delete":
            st.subheader("🗑️ Delete Feedback")
            st.warning("⚠️ This action will permanently delete the feedback and create an audit trail.")
            
            feedback_id = st.number_input("Feedback ID to Delete", min_value=1, value=1)
            
            if st.button("Delete Feedback", type="secondary"):
                # Confirmation
                if st.checkbox("I confirm this deletion"):
                    result = crud.delete_feedback(feedback_id)
                    if result['success']:
                        st.success(f"✓ {result['message']}")
                    else:
                        st.error(f"✗ {result['message']}")
    
    except Exception as e:
        st.error(f"Error in feedback operations: {str(e)}")
    
    finally:
        crud.close()


# ============================================================================
# Page: Admin Tools
# ============================================================================

def page_admin_tools():
    st.title("🔧 Admin Tools")
    
    crud = get_crud()
    
    if crud is None:
        st.warning("🔧 **Database Setup Required**")
        st.markdown("""
        Admin tools require database connection. Please set up PostgreSQL first:
        
        1. Install PostgreSQL from [postgresql.org](https://www.postgresql.org/download/)
        2. Run `python db_check_and_patch.py` in terminal
        3. Then come back here
        """)
        return
    
    st.warning("⚠️ These tools perform database operations. Use with caution.")
    
    # db_check_and_patch
    st.subheader("Database Schema Check & Patch")
    if st.button("Run db_check_and_patch.py"):
        try:
            st.info("⏳ Running schema check and patch...")
            result = subprocess.run(
                [sys.executable, "db_check_and_patch.py"],
                cwd=os.getcwd(),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                st.success("✓ Schema check completed")
                if os.path.exists("db_patch_report.txt"):
                    with open("db_patch_report.txt", "r") as f:
                        report = f.read()
                    st.text_area("Patch Report", report, height=300)
            else:
                st.error(f"✗ Error: {result.stderr}")
        except Exception as e:
            st.error(f"✗ Execution failed: {str(e)}")
    
    st.divider()
    
    # bulk_load
    st.subheader("Bulk Load Dataset from Hugging Face")
    if st.button("Run bulk_load.py"):
        try:
            st.info("⏳ Loading dataset from Hugging Face (this may take a while)...")
            result = subprocess.run(
                [sys.executable, "bulk_load.py"],
                cwd=os.getcwd(),
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                st.success("✓ Bulk load completed")
                if os.path.exists("inserted_ids.csv"):
                    df = pd.read_csv("inserted_ids.csv")
                    st.dataframe(df, use_container_width=True)
            else:
                st.error(f"✗ Error: {result.stderr}")
        except Exception as e:
            st.error(f"✗ Execution failed: {str(e)}")
    
    st.divider()
    
    # populate_sentiment
    st.subheader("Populate Missing Sentiment Records")
    use_model = st.checkbox("Use ML model for sentiment (if available)", value=True)
    
    if st.button("Run populate_sentiment.py"):
        try:
            st.info("⏳ Populating sentiment records...")
            args = [sys.executable, "populate_sentiment.py"]
            if not use_model:
                args.append("--no-model")
            
            result = subprocess.run(
                args,
                cwd=os.getcwd(),
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                st.success("✓ Sentiment population completed")
                if os.path.exists("sentiment_populate_log.csv"):
                    df = pd.read_csv("sentiment_populate_log.csv")
                    st.dataframe(df, use_container_width=True)
            else:
                st.error(f"✗ Error: {result.stderr}")
        except Exception as e:
            st.error(f"✗ Execution failed: {str(e)}")


# ============================================================================
# Page: Custom Queries
# ============================================================================

def page_custom_queries():
    st.title("🔍 Custom Queries (Read-Only)")
    
    crud = get_crud()
    
    if crud is None:
        show_setup_required()
        return
    
    st.warning("Only SELECT queries are allowed. No data modifications.")
    
    query = st.text_area(
        "Enter SQL Query (SELECT only)",
        placeholder="SELECT * FROM feedback LIMIT 10",
        height=150
    )
    
    if st.button("Execute Query"):
        if not query.strip().upper().startswith('SELECT'):
            st.error("✗ Only SELECT queries are allowed")
        else:
            try:
                # This would connect and execute read-only query
                st.info("✓ Query would be executed here (read-only mode)")
                st.code(query, language="sql")
            except Exception as e:
                st.error(f"✗ Query failed: {str(e)}")


# ============================================================================
# Main App
# ============================================================================

def main():
    # Sidebar navigation
    st.sidebar.title("📚 Navigation")
    page = st.sidebar.radio(
        "Select Page",
        ["Dashboard", "Course Dashboard", "Feedback Ops", "Admin Tools", "Custom Queries"]
    )
    
    st.sidebar.divider()
    st.sidebar.markdown("### About")
    st.sidebar.info(
        """
        **Student Feedback Analysis System**
        
        Practical database application for analyzing student feedback with:
        - Aspect-level sentiment analysis
        - Course risk alerts
        - Audit logging
        - Data integrity
        """
    )
    
    # Route to pages
    if page == "Dashboard":
        page_dashboard()
    elif page == "Course Dashboard":
        page_course_dashboard()
    elif page == "Feedback Ops":
        page_feedback_operations()
    elif page == "Admin Tools":
        page_admin_tools()
    elif page == "Custom Queries":
        page_custom_queries()


if __name__ == '__main__':
    main()
