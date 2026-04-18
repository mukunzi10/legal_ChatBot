"""Run once to create a default admin account."""
from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    db.create_all()
    if not User.query.filter_by(email='admin@lcs.rw').first():
        admin = User(full_name='System Admin', email='admin@lcs.rw', role='admin')
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print("✓ Admin created  →  email: admin@lcs.rw  |  password: Admin@1234")
    else:
        print("Admin already exists.")
