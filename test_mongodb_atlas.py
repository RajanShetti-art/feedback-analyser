"""
test_mongodb_atlas.py

Test MongoDB Atlas connection
"""

import os
from dotenv import load_dotenv

print("""
╔════════════════════════════════════════════════════════════════╗
║        MONGODB ATLAS CONNECTION TEST                           ║
╚════════════════════════════════════════════════════════════════╝
""")

load_dotenv()

# Check current config
mongodb_url = os.getenv('MONGODB_URL', '')
use_mongo = os.getenv('USE_MONGODB', 'false').lower() == 'true'

print(f"Current Configuration:")
print(f"  USE_MONGODB: {use_mongo}")
print(f"  MONGODB_URL configured: {'✓' if 'mongodb' in mongodb_url else '✗'}")

if 'mongodb+srv' not in mongodb_url:
    print("\n❌ MongoDB Atlas connection not configured")
    print("\nTo configure:")
    print("1. Create account: https://www.mongodb.com/cloud/atlas")
    print("2. Create free M0 cluster")
    print("3. Create database user (Security > Database Access)")
    print("4. Whitelist IP (Security > Network Access)")
    print("5. Get connection string (Deployment > Connect > Drivers > Python)")
    print("6. Update .env file with:")
    print("   MONGODB_URL=mongodb+srv://user:password@cluster0.xxxxx.mongodb.net/feedback_db?retryWrites=true&w=majority")
    print("   USE_MONGODB=true")
else:
    print("\n🔄 Testing MongoDB Atlas connection...")
    
    try:
        from pymongo import MongoClient
        
        # Create connection
        client = MongoClient(mongodb_url, serverSelectionTimeoutMS=5000)
        
        # Test connection
        client.admin.command('ismaster')
        
        print("✅ Successfully connected to MongoDB Atlas!")
        
        # Get database info
        db = client['feedback_db']
        collections = db.list_collection_names()
        
        print(f"\n📊 Database: feedback_db")
        print(f"   Collections: {len(collections)}")
        if collections:
            print(f"   - {', '.join(collections)}")
        
        # Check if data exists
        feedback_count = db['feedback'].count_documents({}) if 'feedback' in collections else 0
        student_count = db['student'].count_documents({}) if 'student' in collections else 0
        
        if feedback_count > 0:
            print(f"\n📈 Data Summary:")
            print(f"   - Feedback entries: {feedback_count}")
            print(f"   - Students: {student_count}")
            print(f"\n✨ Ready to use MongoDB with the Streamlit app!")
        else:
            print(f"\n💡 Database is empty. Run: python load_to_mongodb.py")
        
    except Exception as e:
        print(f"❌ Connection failed!")
        print(f"\nError: {e}")
        print("\n🔍 Troubleshooting:")
        print("  1. Check username/password in connection string")
        print("  2. Verify IP is whitelisted (Network Access)")
        print("  3. Try 'Allow Access from Anywhere' (0.0.0.0/0)")
        print("  4. Check cluster is running (Deployments page)")
        print("  5. Try simpler password without special characters")

print("\n" + "="*60)
