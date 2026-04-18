from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from functools import wraps
from app import db
from app.models import User, ChatSession, QueryLog, AuditLog
from app.services.auth_service import log_audit
from datetime import datetime, timedelta
import os

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

GUEST_LIMIT_KEY = 'GUEST_QUERY_LIMIT'


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route('/metrics', methods=['GET'])
@admin_required
def metrics():
    today = datetime.utcnow().date()
    active_users = User.query.filter_by(is_active=True).count()
    daily_queries = QueryLog.query.filter(
        db.func.date(QueryLog.timestamp) == today
    ).count()
    total_sessions = ChatSession.query.count()

    ratings = db.session.query(QueryLog.rating, db.func.count()).group_by(QueryLog.rating).all()
    rating_dist = {str(r): c for r, c in ratings}

    return jsonify({
        'active_users': active_users,
        'daily_queries': daily_queries,
        'total_sessions': total_sessions,
        'rating_distribution': rating_dist
    }), 200


@admin_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    users = User.query.all()
    return jsonify([u.to_dict() for u in users]), 200


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    actor_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    old_role = user.role
    if 'role' in data:
        user.role = data['role']
        log_audit(actor_id, 'ROLE_CHANGED', 'User', user_id, old_val=old_role, new_val=data['role'], ip=request.remote_addr)
    if 'is_active' in data:
        user.is_active = data['is_active']
        log_audit(actor_id, 'USER_STATUS_CHANGED', 'User', user_id, new_val=str(data['is_active']), ip=request.remote_addr)

    db.session.commit()
    return jsonify({'message': 'User updated', 'user': user.to_dict()}), 200


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    actor_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    log_audit(actor_id, 'USER_DELETED', 'User', user_id, ip=request.remote_addr)
    return jsonify({'message': 'User deleted'}), 200


@admin_bp.route('/conversations', methods=['GET'])
@admin_required
def list_conversations():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    sessions = ChatSession.query.order_by(ChatSession.started_at.desc()).paginate(page=page, per_page=per_page)
    return jsonify({
        'sessions': [s.to_dict() for s in sessions.items],
        'total': sessions.total,
        'pages': sessions.pages,
        'page': page
    }), 200


@admin_bp.route('/audit-logs', methods=['GET'])
@admin_required
def audit_logs():
    page = request.args.get('page', 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(page=page, per_page=50)
    return jsonify({
        'logs': [l.to_dict() for l in logs.items],
        'total': logs.total,
        'pages': logs.pages
    }), 200


@admin_bp.route('/config/guest-limit', methods=['PUT'])
@admin_required
def set_guest_limit():
    data = request.get_json()
    limit = data.get('limit')
    if not isinstance(limit, int) or limit < 1:
        return jsonify({'error': 'Limit must be a positive integer'}), 400
    os.environ[GUEST_LIMIT_KEY] = str(limit)
    return jsonify({'message': f'Guest query limit updated to {limit}'}), 200
