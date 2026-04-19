#!/usr/bin/env python3
"""
Quick status check for Rwanda Legal AI system.
Run this to diagnose common issues.
"""
import os
import sys
import subprocess
import json

def check_mark(condition):
    return "✅" if condition else "❌"

def check_python():
    """Check Python version"""
    version = sys.version_info
    is_ok = version.major == 3 and version.minor >= 8
    print(f"{check_mark(is_ok)} Python {version.major}.{version.minor}.{version.micro}")
    return is_ok

def check_venv():
    """Check if virtual environment exists"""
    venv_path = os.path.join("backend", "venv")
    exists = os.path.exists(venv_path)
    print(f"{check_mark(exists)} Virtual environment: {venv_path}")
    return exists

def check_env_file():
    """Check if .env file exists"""
    env_path = os.path.join("backend", ".env")
    exists = os.path.exists(env_path)
    print(f"{check_mark(exists)} Environment file: {env_path}")
    return exists

def check_database():
    """Check if database exists"""
    db_path = os.path.join("backend", "legal_chatbot.db")
    exists = os.path.exists(db_path)
    print(f"{check_mark(exists)} Database: {db_path}")
    return exists

def check_datasets():
    """Check if dataset files exist"""
    data_dir = os.path.join("backend", "app", "data")
    required_files = [
        "gbv_family_law_dataset_v2.json",
        "criminal_law_dataset.json",
        "civil_law_dataset.json",
        "land_law_dataset.json",
        "commercial_law_dataset.json",
        "constitutional_law_dataset.json",
        "judicial_decisions.json",
        "evaluation_set.json"
    ]
    
    all_exist = True
    for filename in required_files:
        filepath = os.path.join(data_dir, filename)
        exists = os.path.exists(filepath)
        if not exists:
            all_exist = False
            print(f"  ❌ Missing: {filename}")
    
    if all_exist:
        print(f"✅ All dataset files present ({len(required_files)} files)")
    return all_exist

def check_embeddings_cache():
    """Check if embeddings are cached"""
    cache_path = os.path.join("backend", "app", "data", "embeddings_cache.pkl")
    exists = os.path.exists(cache_path)
    status = "cached" if exists else "will be computed on first run"
    print(f"{check_mark(True)} Embeddings: {status}")
    return exists

def check_node_modules():
    """Check if node_modules exists"""
    node_modules = os.path.join("frontend", "node_modules")
    exists = os.path.exists(node_modules)
    print(f"{check_mark(exists)} Frontend dependencies: {node_modules}")
    return exists

def check_backend_running():
    """Check if backend is running"""
    try:
        import requests
        response = requests.get("http://localhost:5000", timeout=2)
        print(f"✅ Backend running on http://localhost:5000")
        return True
    except:
        print(f"❌ Backend not running on http://localhost:5000")
        return False

def check_frontend_running():
    """Check if frontend is running"""
    try:
        import requests
        response = requests.get("http://localhost:3000", timeout=2)
        print(f"✅ Frontend running on http://localhost:3000")
        return True
    except:
        print(f"❌ Frontend not running on http://localhost:3000")
        return False

def count_dataset_entries():
    """Count total dataset entries"""
    data_dir = os.path.join("backend", "app", "data")
    dataset_files = [
        "gbv_family_law_dataset_v2.json",
        "criminal_law_dataset.json",
        "civil_law_dataset.json",
        "land_law_dataset.json",
        "commercial_law_dataset.json",
        "constitutional_law_dataset.json"
    ]
    
    total = 0
    for filename in dataset_files:
        filepath = os.path.join(data_dir, filename)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    total += len(data)
            except:
                pass
    
    print(f"📊 Total legal entries: {total}")
    return total

def main():
    print("=" * 60)
    print("Rwanda Legal AI - System Status Check")
    print("=" * 60)
    print()
    
    print("📦 Dependencies:")
    check_python()
    check_venv()
    check_node_modules()
    print()
    
    print("⚙️  Configuration:")
    check_env_file()
    check_database()
    print()
    
    print("📚 Data:")
    check_datasets()
    check_embeddings_cache()
    count_dataset_entries()
    print()
    
    print("🚀 Services:")
    backend_running = check_backend_running()
    frontend_running = check_frontend_running()
    print()
    
    print("=" * 60)
    print("Summary:")
    print("=" * 60)
    
    if backend_running and frontend_running:
        print("✅ System is fully operational!")
        print("   Backend: http://localhost:5000")
        print("   Frontend: http://localhost:3000")
    elif backend_running:
        print("⚠️  Backend is running, but frontend is not.")
        print("   Start frontend: cd frontend && npm start")
    elif frontend_running:
        print("⚠️  Frontend is running, but backend is not.")
        print("   Start backend: cd backend && venv\\Scripts\\activate && python run.py")
    else:
        print("❌ Neither backend nor frontend is running.")
        print()
        print("To start:")
        print("  1. Backend:  cd backend && venv\\Scripts\\activate && python run.py")
        print("  2. Frontend: cd frontend && npm start")
    
    print()
    print("For troubleshooting, see: TROUBLESHOOTING.md")
    print("=" * 60)

if __name__ == "__main__":
    main()
