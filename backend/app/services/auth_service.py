import random
import string
from datetime import datetime, timedelta
from flask import current_app
from flask_mail import Message
from app import mail
from app.models import User, AuditLog
from app import db

# In-memory OTP store {email: {otp, expires_at}}
_otp_store = {}

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def log_audit(actor_id, action, entity_type=None, entity_id=None, old_val=None, new_val=None, ip=None):
    log = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        old_value=old_val,
        new_value=new_val,
        ip_address=ip
    )
    db.session.add(log)
    db.session.commit()


def check_account_lock(user: User) -> bool:
    """Returns True if account is currently locked."""
    if user.locked_until and user.locked_until > datetime.utcnow():
        return True
    return False


def handle_failed_login(user: User):
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
        user.locked_until = datetime.utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
    db.session.commit()


def handle_successful_login(user: User):
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    db.session.commit()


def generate_otp(email: str) -> str:
    otp = ''.join(random.choices(string.digits, k=6))
    _otp_store[email] = {
        'otp': otp,
        'expires_at': datetime.utcnow() + timedelta(minutes=10)
    }
    return otp


def verify_otp(email: str, otp: str) -> bool:
    record = _otp_store.get(email)
    if not record:
        return False
    if record['expires_at'] < datetime.utcnow():
        del _otp_store[email]
        return False
    if record['otp'] == otp:
        del _otp_store[email]
        return True
    return False


def send_otp_email(email: str, otp: str):
    if not current_app.config.get('MAIL_USERNAME'):
        # Dev mode — print OTP to console instead of sending email
        print(f"\n[DEV] OTP for {email}: {otp}\n")
        return
    try:
        msg = Message(
            subject="Legal Chatbot — Password Reset OTP",
            sender=current_app.config['MAIL_USERNAME'],
            recipients=[email],
            body=f"Your OTP for password reset is: {otp}\nThis code expires in 10 minutes."
        )
        mail.send(msg)
    except Exception as e:
        current_app.logger.error(f"Failed to send OTP email: {e}")
        print(f"\n[DEV] OTP for {email}: {otp}\n")
