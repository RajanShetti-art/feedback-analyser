"""
inspect_api.py

Inspect the actual data structure from HuggingFace API.
"""

import requests
import json

dataset_name = "NLPC-UOM/Student_feedback_analysis_dataset"

# Get first rows
url = f"https://datasets-server.huggingface.co/first-rows?dataset={dataset_name}&config=default&split=train"

try:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    
    print("=" * 60)
    print("DATASET INFO")
    print("=" * 60)
    
    rows = data.get('rows', [])
    print(f"\nTotal rows in response: {len(rows)}")
    
    if rows:
        print("\n" + "=" * 60)
        print("FIRST ROW STRUCTURE")
        print("=" * 60)
        
        row = rows[0]
        print(f"\nKeys in first row: {list(row.keys())}")
        
        print("\nFull first row:")
        print(json.dumps(row, indent=2))
        
        print("\n" + "=" * 60)
        print("FIELD ANALYSIS")
        print("=" * 60)
        
        for key, value in row.items():
            print(f"\n{key}:")
            print(f"  Type: {type(value).__name__}")
            print(f"  Value: {str(value)[:100]}")
    
except Exception as e:
    print(f"❌ Error: {e}")
