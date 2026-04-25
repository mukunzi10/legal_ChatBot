from app import create_app, db
from app.models import User

app = create_app()
with app.app_context():
    admin = User.query.filter_by(email='admin@lcs.rw').first()
    if not admin:
        print("ERROR: Admin not found - recreating...")
        admin = User(full_name='System Admin', email='admin@lcs.rw', role='admin', is_active=True)
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print("Admin created.")

    print("Admin account status:")
    print(f"  email:           {admin.email}")
    print(f"  role:            {admin.role}")
    print(f"  is_active:       {admin.is_active}")
    print(f"  locked_until:    {admin.locked_until}")
    print(f"  failed_attempts: {admin.failed_login_attempts}")
    print(f"  password_hash:   {admin.password_hash[:30]}...")

    ok = admin.check_password('Admin@1234')
    print(f"  password OK:     {ok}")

    if not ok:
        print("\nResetting password...")
        admin.set_password('Admin@1234')
        admin.is_active = True
        admin.failed_login_attempts = 0
        admin.locked_until = None
        db.session.commit()
        print(f"  password OK now: {admin.check_password('Admin@1234')}")

    print("\nAll users in DB:")
    for u in User.query.all():
        print(f"  {u.email} | {u.role} | active={u.is_active}")
