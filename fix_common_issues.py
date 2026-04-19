#!/usr/bin/env python3
"""
Fix common issues in the Rwanda Legal AI system.
Run this script to automatically fix common problems.
"""
import os
import sys
import json

def fix_gazette_registry():
    """Ensure gazette registry exists and is valid."""
    registry_path = 'backend/app/data/gazette_registry.json'
    
    if not os.path.exists(registry_path):
        print("Creating gazette registry...")
        os.makedirs(os.path.dirname(registry_path), exist_ok=True)
        
        default_registry = {
            "59/2008": {
                "title": "Law on Prevention and Punishment of Gender-Based Violence",
                "publication_date": "2008-09-10",
                "gazette_number": "Official Gazette nº Special of 10/09/2008",
                "download_url": "https://www.officialgazette.gov.rw/fileadmin/user_upload/Amategeko/Law_N_59_2008.pdf",
                "pages": "1-15",
                "registered_at": "2026-04-18T00:00:00"
            },
            "01/2012": {
                "title": "Organic Law instituting the Penal Code",
                "publication_date": "2012-05-02",
                "gazette_number": "Official Gazette nº Special of 14/06/2012",
                "download_url": "https://www.officialgazette.gov.rw/fileadmin/user_upload/Amategeko/Penal_Code.pdf",
                "pages": "1-200",
                "registered_at": "2026-04-18T00:00:00"
            },
            "43/2013": {
                "title": "Law governing land in Rwanda",
                "publication_date": "2013-06-16",
                "gazette_number": "Official Gazette nº 30 of 22/07/2013",
                "download_url": "https://www.officialgazette.gov.rw/fileadmin/user_upload/Amategeko/Land_Law.pdf",
                "pages": "1-50",
                "registered_at": "2026-04-18T00:00:00"
            },
            "01/2003": {
                "title": "Constitution of the Republic of Rwanda",
                "publication_date": "2003-06-04",
                "gazette_number": "Official Gazette nº Special of 04/06/2003",
                "download_url": "https://www.officialgazette.gov.rw/fileadmin/user_upload/Amategeko/Constitution.pdf",
                "pages": "1-80",
                "registered_at": "2026-04-18T00:00:00"
            }
        }
        
        with open(registry_path, 'w', encoding='utf-8') as f:
            json.dump(default_registry, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Created gazette registry at {registry_path}")
    else:
        print(f"✓ Gazette registry exists at {registry_path}")

def fix_env_file():
    """Ensure .env file exists."""
    env_path = 'backend/.env'
    
    if not os.path.exists(env_path):
        print("Creating .env file...")
        
        env_content = """FLASK_ENV=development
SECRET_KEY=dev-secret-key-change-in-production
JWT_SECRET_KEY=dev-jwt-secret-change-in-production

# Database - Using SQLite (file-based, no MySQL needed)
# The app will use SQLite by default with legal_chatbot.db

# OpenAI (optional - falls back to TF-IDF search if not set)
OPENAI_API_KEY=

# Mail (for OTP password reset - optional for testing)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=
MAIL_PASSWORD=

# Guest query limit per session
GUEST_QUERY_LIMIT=3

# JWT expiry in hours
JWT_EXPIRY_HOURS=8

# Allowed CORS origins (comma-separated)
CORS_ORIGINS=http://localhost:3000
"""
        
        with open(env_path, 'w') as f:
            f.write(env_content)
        
        print(f"✓ Created .env file at {env_path}")
    else:
        print(f"✓ .env file exists at {env_path}")

def fix_directories():
    """Ensure all required directories exist."""
    directories = [
        'backend/app/data',
        'backend/app/data/gazettes',
        'backend/app/data/evaluation_logs',
        'backend/app/data/usability_results'
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            print(f"✓ Created directory: {directory}")
        else:
            print(f"✓ Directory exists: {directory}")

def check_dataset_files():
    """Check if all dataset files exist."""
    data_dir = 'backend/app/data'
    required_files = [
        'gbv_family_law_dataset_v2.json',
        'criminal_law_dataset.json',
        'civil_law_dataset.json',
        'land_law_dataset.json',
        'commercial_law_dataset.json',
        'constitutional_law_dataset.json',
        'judicial_decisions.json',
        'evaluation_set.json'
    ]
    
    missing = []
    for filename in required_files:
        filepath = os.path.join(data_dir, filename)
        if os.path.exists(filepath):
            print(f"✓ Dataset file exists: {filename}")
        else:
            print(f"✗ Missing dataset file: {filename}")
            missing.append(filename)
    
    if missing:
        print(f"\n⚠ Warning: {len(missing)} dataset files are missing")
        print("These files should be present in backend/app/data/")
    else:
        print("\n✓ All dataset files present")

def fix_imports():
    """Check if all required Python packages are installed."""
    print("\nChecking Python packages...")
    
    required_packages = [
        'flask',
        'flask_sqlalchemy',
        'flask_jwt_extended',
        'flask_cors',
        'flask_bcrypt',
        'nltk',
        'sklearn',
        'openai',
        'sentence_transformers',
        'fitz'  # PyMuPDF
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package} installed")
        except ImportError:
            print(f"✗ {package} NOT installed")
            missing.append(package)
    
    if missing:
        print(f"\n⚠ Warning: {len(missing)} packages are missing")
        print("Run: pip install -r backend/requirements.txt")
    else:
        print("\n✓ All required packages installed")

def main():
    print("=" * 60)
    print("Rwanda Legal AI - Common Issues Fixer")
    print("=" * 60)
    print()
    
    # Change to project root if needed
    if os.path.exists('backend') and os.path.exists('frontend'):
        print("✓ Running from project root")
    else:
        print("✗ Please run this script from the project root directory")
        sys.exit(1)
    
    print("\n1. Fixing directories...")
    fix_directories()
    
    print("\n2. Fixing .env file...")
    fix_env_file()
    
    print("\n3. Fixing gazette registry...")
    fix_gazette_registry()
    
    print("\n4. Checking dataset files...")
    check_dataset_files()
    
    print("\n5. Checking Python packages...")
    fix_imports()
    
    print("\n" + "=" * 60)
    print("Fix Complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Restart backend: cd backend && venv\\Scripts\\activate && python run.py")
    print("2. Start frontend: cd frontend && npm start")
    print("=" * 60)

if __name__ == "__main__":
    main()
