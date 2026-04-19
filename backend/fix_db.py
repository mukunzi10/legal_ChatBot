"""
One-time script to add missing columns to chat_sessions table.
Run with: python fix_db.py
"""
from app import create_app, db
import sqlalchemy as sa
from sqlalchemy import inspect, text

app = create_app()

with app.app_context():
    bind = db.engine.connect()
    inspector = inspect(db.engine)
    existing_cols = [col['name'] for col in inspector.get_columns('chat_sessions')]
    print(f"Existing columns: {existing_cols}")

    with db.engine.begin() as conn:
        if 'session_role' not in existing_cols:
            conn.execute(text(
                "ALTER TABLE chat_sessions ADD COLUMN session_role ENUM('citizen','law_student','professional_lawyer') DEFAULT 'citizen'"
            ))
            print("Added: session_role")

        if 'is_saved' not in existing_cols:
            conn.execute(text(
                "ALTER TABLE chat_sessions ADD COLUMN is_saved TINYINT(1) NOT NULL DEFAULT 0"
            ))
            print("Added: is_saved")

        if 'title' not in existing_cols:
            conn.execute(text(
                "ALTER TABLE chat_sessions ADD COLUMN title VARCHAR(200) DEFAULT NULL"
            ))
            print("Added: title")

        if 'saved_at' not in existing_cols:
            conn.execute(text(
                "ALTER TABLE chat_sessions ADD COLUMN saved_at DATETIME DEFAULT NULL"
            ))
            print("Added: saved_at")

    print("\nDone. All missing columns have been added.")
