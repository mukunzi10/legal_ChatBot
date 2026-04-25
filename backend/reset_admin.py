from app import create_app, db
from app.models import User

app = create_app()
with app.app_context():
    admin = User.query.filter_by(email='admin@lcs.rw').first()
    if admin:
        admin.failed_login_attempts = 0
        admin.locked_until = None
        admin.is_active = True
        admin.set_password('Admin@1234')
        db.session.commit()
        print(f"✓ Admin reset — password check: {admin.check_password('Admin@1234')}")
        print(f"  Email:    admin@lcs.rw")
        print(f"  Password: Admin@1234")
    else:
        print("Admin not found")
