from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from functools import wraps
from app import db
from app.models import User, ChatSession, QueryLog, AuditLog, EscalationRequest
from app.services.auth_service import log_audit
from app.services.nlp_service import nlp_service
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
    actor_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    old_role = user.role
    if 'role' in data:
        allowed_roles = ['admin', 'legal_reviewer', 'registered_user']
        if data['role'] not in allowed_roles:
            return jsonify({'error': f'Invalid role. Must be one of: {allowed_roles}'}), 400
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
    actor_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    # Prevent admin from deleting themselves
    if actor_id == user_id:
        return jsonify({'error': 'Cannot delete your own account'}), 400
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


@admin_bp.route('/config/retrieval-mode', methods=['PUT'])
@admin_required
def set_retrieval_mode():
    """Switch retrieval mode live without restarting the service."""
    data = request.get_json()
    mode = data.get('mode', '')
    if mode not in ('semantic', 'tfidf', 'hybrid'):
        return jsonify({'error': 'mode must be one of: semantic, tfidf, hybrid'}), 400
    try:
        nlp_service.retrieval_engine.set_mode(mode)
        return jsonify({'message': f'Retrieval mode set to {mode}', 'mode': nlp_service.retrieval_engine.mode}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/metrics/domains', methods=['GET'])
@admin_required
def domain_metrics():
    """Query volume, ratings, and no-match rate broken down by legal domain."""
    days = request.args.get('days', 30, type=int)
    since = datetime.utcnow() - timedelta(days=days)

    rows = db.session.query(
        QueryLog.domain,
        db.func.count(QueryLog.query_id).label('total'),
        db.func.sum(db.case((QueryLog.rating == 1, 1), else_=0)).label('helpful'),
        db.func.sum(db.case((QueryLog.rating == -1, 1), else_=0)).label('not_helpful'),
        db.func.sum(db.case((QueryLog.retrieval_source == 'no_match', 1), else_=0)).label('no_match'),
    ).filter(QueryLog.timestamp >= since).group_by(QueryLog.domain).all()

    result = []
    for row in rows:
        total = row.total or 0
        no_match = row.no_match or 0
        result.append({
            'domain': row.domain or 'unknown',
            'total_queries': total,
            'helpful': row.helpful or 0,
            'not_helpful': row.not_helpful or 0,
            'no_match_count': no_match,
            'no_match_rate_pct': round(no_match / total * 100, 1) if total > 0 else 0,
            'alert': (no_match / total * 100 > 20) if total > 0 else False,
        })

    return jsonify({
        'period_days': days,
        'domains': result,
        'retrieval_mode': nlp_service.retrieval_engine.mode,
        'total_dataset_entries': len(nlp_service.dataset),
    }), 200


@admin_bp.route('/escalations', methods=['GET'])
@admin_required
def list_escalations():
    """List all escalation requests with status."""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status')
    query = EscalationRequest.query.order_by(EscalationRequest.created_at.desc())
    if status_filter:
        query = query.filter_by(status=status_filter)
    paginated = query.paginate(page=page, per_page=20)
    return jsonify({
        'escalations': [e.to_dict() for e in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'page': page,
    }), 200


@admin_bp.route('/escalations/<int:request_id>', methods=['PUT'])
@admin_required
def update_escalation(request_id):
    """Update escalation status to referred or closed."""
    actor_id = int(get_jwt_identity())
    escalation = EscalationRequest.query.get_or_404(request_id)
    data = request.get_json()
    new_status = data.get('status')
    if new_status not in ('referred', 'closed'):
        return jsonify({'error': 'status must be referred or closed'}), 400

    old_status = escalation.status
    escalation.status = new_status
    if new_status == 'referred':
        escalation.referred_at = datetime.utcnow()
    elif new_status == 'closed':
        escalation.closed_at = datetime.utcnow()

    db.session.commit()
    log_audit(actor_id, 'ESCALATION_STATUS_CHANGED', 'EscalationRequest', request_id,
              old_val=old_status, new_val=new_status, ip=request.remote_addr)
    return jsonify({'message': f'Escalation updated to {new_status}', 'escalation': escalation.to_dict()}), 200


@admin_bp.route('/evaluate/baseline', methods=['GET'])
@admin_required
def run_baseline_evaluation():
    """Run baseline comparison: TF-IDF vs current retrieval mode."""
    try:
        from app.services.baseline_evaluator import BaselineEvaluator
        evaluator = BaselineEvaluator(nlp_service.retrieval_engine, nlp_service.dataset)
        report = evaluator.run()
        
        # Save with versioning
        if report.get('success'):
            evaluator.save_report(report)
        
        return jsonify(report), 200
    except Exception as e:
        return jsonify({'error': f'Evaluation failed: {str(e)}'}), 500


@admin_bp.route('/evaluate/history', methods=['GET'])
@admin_required
def get_evaluation_history():
    """Get historical evaluation reports for longitudinal analysis."""
    try:
        from app.services.baseline_evaluator import BaselineEvaluator
        evaluator = BaselineEvaluator(nlp_service.retrieval_engine, nlp_service.dataset)
        history = evaluator.get_evaluation_history()
        return jsonify({'history': history, 'count': len(history)}), 200
    except Exception as e:
        return jsonify({'error': f'Failed to load history: {str(e)}'}), 500


@admin_bp.route('/usability/questionnaire', methods=['GET'])
def get_usability_questionnaire():
    """Get SUS questionnaire for user evaluation."""
    try:
        from app.services.usability_evaluator import UsabilityEvaluator
        evaluator = UsabilityEvaluator()
        return jsonify(evaluator.get_questionnaire()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/usability/submit', methods=['POST'])
@jwt_required()
def submit_usability_evaluation():
    """Submit SUS evaluation responses."""
    try:
        from app.services.usability_evaluator import UsabilityEvaluator
        
        user_id = int(get_jwt_identity())
        claims = get_jwt()
        data = request.get_json()
        
        responses = data.get('responses', [])
        role = data.get('role') or claims.get('session_role', 'citizen')
        demographics = data.get('demographics', {})
        
        evaluator = UsabilityEvaluator()
        result = evaluator.record_evaluation(user_id, role, responses, demographics)
        
        return jsonify({
            'message': 'Evaluation recorded successfully',
            'sus_score': result['sus_score'],
            'interpretation': result['interpretation']
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to record evaluation: {str(e)}'}), 500


@admin_bp.route('/usability/report', methods=['GET'])
@admin_required
def get_usability_report():
    """Get usability evaluation report with scores per role."""
    try:
        from app.services.usability_evaluator import UsabilityEvaluator
        evaluator = UsabilityEvaluator()
        report = evaluator.get_report()
        return jsonify(report), 200
    except Exception as e:
        return jsonify({'error': f'Failed to generate report: {str(e)}'}), 500
