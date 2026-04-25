"""
Fix 401 Login Error
Run with: python fix_login.py

This script:
1. Creates all database tables if missing
2. Resets/creates the admin account
3. Verifies the password hash works
4. Shows all users in the database
"""
from app import create_app, db, bcrypt
from app.models import User

app = create_app()

with app.app_context():
    # Step 1: Ensure all tables exist
    print("="*60)
    print("FIXING LOGIN - 401 ERROR")
    print("="*60)

    print("\n[1] Creating database tables...")
    db.create_all()
    print("✓ Tables ready")

    # Step 2: Show existing users
    print("\n[2] Existing users in database:")
    users = User.query.all()
    if not users:
        print("  ⚠ No users found in database")
    else:
        for u in users:
            print(f"  - {u.email} | role={u.role} | active={u.is_active} | "
                  f"locked={u.locked_until is not None}")

    # Step 3: Reset or create admin
    print("\n[3] Resetting admin account...")
    admin = User.query.filter_by(email='admin@lcs.rw').first()

    if admin:
        # Reset password and unlock
        admin.set_password('Admin@1234')
        admin.is_active = True
        admin.failed_login_attempts = 0
        admin.locked_until = None
        admin.role = 'admin'
        db.session.commit()
        print("✓ Admin password reset to: Admin@1234")
    else:
        # Create fresh admin
        admin = User(
            full_name='System Admin',
            email='admin@lcs.rw',
            role='admin',
            is_active=True
        )
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print("✓ Admin created")

    # Step 4: Verify password hash works
    print("\n[4] Verifying password hash...")
    test = User.query.filter_by(email='admin@lcs.rw').first()
    if test and test.check_password('Admin@1234'):
        print("✓ Password verification: PASSED")
    else:
        print("✗ Password verification: FAILED")

    # Step 5: Unlock any locked users
    print("\n[5] Unlocking all locked accounts...")
    locked = User.query.filter(User.locked_until.isnot(None)).all()
    for u in locked:
        u.locked_until = None
        u.failed_login_attempts = 0
    db.session.commit()
    print(f"✓ Unlocked {len(locked)} account(s)")

    # Final summary
    print("\n" + "="*60)
    print("LOGIN CREDENTIALS")
    print("="*60)
    print(f"  URL:      http://localhost:3000/login")
    print(f"  Email:    admin@lcs.rw")
    print(f"  Password: Admin@1234")
    print("="*60)
    print("\nRestart the backend server and try logging in again.")
