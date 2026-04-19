from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models import User, AuditLog
from app.services.auth_service import (
    check_account_lock, handle_failed_login, handle_successful_login,
    generate_otp, verify_otp, send_otp_email, log_audit
)
from datetime import timedelta
import os

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

JWT_EXPIRY = int(os.getenv('JWT_EXPIRY_HOURS', 8))


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    required = ['full_name', 'email', 'password']
    if not all(k in data for k in required):
        return jsonify({'error': 'full_name, email, and password are required'}), 400

    if len(data['password']) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    if User.query.filter_by(email=data['email'].lower()).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(full_name=data['full_name'], email=data['email'].lower())
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()

    log_audit(user.user_id, 'USER_REGISTERED', 'User', user.user_id, ip=request.remote_addr)
    return jsonify({'message': 'Registration successful', 'user': user.to_dict()}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data.get('email', '').lower()).first()

    if not user or not user.is_active:
        return jsonify({'error': 'Invalid credentials'}), 401

    if check_account_lock(user):
        return jsonify({'error': 'Account locked. Try again in 15 minutes.'}), 423

    if not user.check_password(data.get('password', '')):
        handle_failed_login(user)
        log_audit(user.user_id, 'LOGIN_FAILED', 'User', user.user_id, ip=request.remote_addr)
        return jsonify({'error': 'Invalid credentials'}), 401

    handle_successful_login(user)
    token = create_access_token(
        identity=str(user.user_id),
        additional_claims={'role': user.role},
        expires_delta=timedelta(hours=JWT_EXPIRY)
    )
    log_audit(user.user_id, 'LOGIN_SUCCESS', 'User', user.user_id, ip=request.remote_addr)
    return jsonify({'access_token': token, 'user': user.to_dict()}), 200


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email', '').lower()
    user = User.query.filter_by(email=email).first()
    if not user:
        # Don't reveal whether email exists
        return jsonify({'message': 'If that email exists, an OTP has been sent.'}), 200

    otp = generate_otp(email)
    send_otp_email(email, otp)
    return jsonify({'message': 'If that email exists, an OTP has been sent.'}), 200


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    data = request.get_json()
    email = data.get('email', '').lower()
    otp = data.get('otp', '')
    new_password = data.get('new_password', '')

    if not new_password or len(new_password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    if not verify_otp(email, otp):
        return jsonify({'error': 'Invalid or expired OTP'}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    user.set_password(new_password)
    db.session.commit()
    log_audit(user.user_id, 'PASSWORD_RESET', 'User', user.user_id, ip=request.remote_addr)
    return jsonify({'message': 'Password reset successful'}), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict()), 200


@auth_bp.route('/update-profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json() or {}

    if 'full_name' in data:
        full_name = data['full_name'].strip()
        if not full_name:
            return jsonify({'error': 'full_name cannot be empty'}), 400
        user.full_name = full_name
    db.session.commit()
    return jsonify({'message': 'Profile updated', 'user': user.to_dict()}), 200
