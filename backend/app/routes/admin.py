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
        'total_dataset_entries': len(nlp_service.retrieval_engine.articles),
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


# ── FR4.3: CSV / PDF Export ───────────────────────────────────────────────────

@admin_bp.route('/reports/export', methods=['GET'])
@admin_required
def export_report():
    """
    Export usage report as CSV or PDF.
    Query params:
      format = csv | pdf  (default: csv)
      period = weekly | monthly  (default: monthly)
    """
    import csv
    import io
    from flask import make_response

    fmt    = request.args.get('format', 'csv').lower()
    period = request.args.get('period', 'monthly').lower()

    days = 7 if period == 'weekly' else 30
    since = datetime.utcnow() - timedelta(days=days)

    # Gather data
    rows = db.session.query(
        QueryLog.domain,
        db.func.count(QueryLog.query_id).label('total'),
        db.func.sum(db.case((QueryLog.rating == 1,  1), else_=0)).label('helpful'),
        db.func.sum(db.case((QueryLog.rating == -1, 1), else_=0)).label('not_helpful'),
        db.func.sum(db.case((QueryLog.retrieval_source == 'no_match', 1), else_=0)).label('no_match'),
    ).filter(QueryLog.timestamp >= since).group_by(QueryLog.domain).all()

    total_queries  = db.session.query(db.func.count(QueryLog.query_id)).filter(QueryLog.timestamp >= since).scalar() or 0
    active_users   = User.query.filter_by(is_active=True).count()
    total_sessions = ChatSession.query.filter(ChatSession.started_at >= since).count()

    report_title = f"Rwanda Legal Chatbot — {period.capitalize()} Usage Report"
    generated_at = datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')

    if fmt == 'csv':
        output = io.StringIO()
        writer = csv.writer(output)

        # Header block
        writer.writerow([report_title])
        writer.writerow([f'Generated: {generated_at}'])
        writer.writerow([f'Period: Last {days} days'])
        writer.writerow([])

        # Summary
        writer.writerow(['SUMMARY'])
        writer.writerow(['Total Queries', total_queries])
        writer.writerow(['Active Users', active_users])
        writer.writerow(['Sessions', total_sessions])
        writer.writerow([])

        # Domain breakdown
        writer.writerow(['DOMAIN BREAKDOWN'])
        writer.writerow(['Domain', 'Total Queries', 'Helpful', 'Not Helpful', 'No-Match', 'No-Match %'])
        for r in rows:
            total = r.total or 0
            no_match = r.no_match or 0
            pct = round(no_match / total * 100, 1) if total > 0 else 0
            writer.writerow([r.domain or 'unknown', total, r.helpful or 0, r.not_helpful or 0, no_match, f'{pct}%'])

        csv_data = output.getvalue()
        response = make_response(csv_data)
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = f'attachment; filename=lcs_report_{period}_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        return response

    elif fmt == 'pdf':
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm

            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm)
            styles = getSampleStyleSheet()
            story  = []

            # Title
            title_style = ParagraphStyle('title', parent=styles['Heading1'], fontSize=16, spaceAfter=6)
            story.append(Paragraph(report_title, title_style))
            story.append(Paragraph(f'Generated: {generated_at} | Period: Last {days} days', styles['Normal']))
            story.append(Spacer(1, 0.4*cm))

            # Summary table
            summary_data = [
                ['Metric', 'Value'],
                ['Total Queries', str(total_queries)],
                ['Active Users', str(active_users)],
                ['Sessions', str(total_sessions)],
            ]
            t = Table(summary_data, colWidths=[8*cm, 6*cm])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a237e')),
                ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
                ('FONTSIZE',   (0,0), (-1,-1), 10),
                ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f5f5f5')]),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.5*cm))

            # Domain breakdown table
            story.append(Paragraph('Domain Breakdown', styles['Heading2']))
            domain_data = [['Domain', 'Queries', 'Helpful', 'Not Helpful', 'No-Match', 'No-Match %']]
            for r in rows:
                total = r.total or 0
                no_match = r.no_match or 0
                pct = round(no_match / total * 100, 1) if total > 0 else 0
                domain_data.append([r.domain or 'unknown', str(total), str(r.helpful or 0), str(r.not_helpful or 0), str(no_match), f'{pct}%'])

            dt = Table(domain_data, colWidths=[4*cm, 2.5*cm, 2.5*cm, 3*cm, 2.5*cm, 3*cm])
            dt.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#3949ab')),
                ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
                ('FONTSIZE',   (0,0), (-1,-1), 9),
                ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f5f5f5')]),
            ]))
            story.append(dt)

            doc.build(story)
            pdf_data = buf.getvalue()
            response = make_response(pdf_data)
            response.headers['Content-Type'] = 'application/pdf'
            response.headers['Content-Disposition'] = f'attachment; filename=lcs_report_{period}_{datetime.utcnow().strftime("%Y%m%d")}.pdf'
            return response

        except ImportError:
            # reportlab not installed — fall back to CSV
            return jsonify({'error': 'PDF export requires reportlab. Install with: pip install reportlab. Use format=csv instead.'}), 501

    return jsonify({'error': 'format must be csv or pdf'}), 400


# ── FR3.6: Flag outdated legal documents ─────────────────────────────────────

@admin_bp.route('/knowledge-base/outdated', methods=['GET'])
@admin_required
def get_outdated_documents():
    """
    FR3.6: Return dataset entries not verified within 90 days.
    Checks publication_date field; flags entries older than 90 days without a recent update.
    """
    import json
    from datetime import timezone

    threshold_days = request.args.get('days', 90, type=int)
    cutoff = datetime.utcnow() - timedelta(days=threshold_days)

    # Load all datasets and check publication dates
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    dataset_files = [
        'gbv_family_law_dataset_v2.json', 'criminal_law_dataset.json',
        'civil_law_dataset.json', 'land_law_dataset.json',
        'commercial_law_dataset.json', 'constitutional_law_dataset.json'
    ]

    outdated = []
    current  = []

    for filename in dataset_files:
        path = os.path.join(data_dir, filename)
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            entries = json.load(f)

        for entry in entries:
            pub_date_str = entry.get('publication_date', '')
            entry_info = {
                'id':               entry.get('id', ''),
                'domain':           entry.get('domain', ''),
                'source_law':       entry.get('source_law', ''),
                'article_reference':entry.get('article_reference', ''),
                'publication_date': pub_date_str,
                'source_file':      filename,
            }

            if not pub_date_str:
                entry_info['flag'] = 'missing_date'
                outdated.append(entry_info)
                continue

            try:
                pub_date = datetime.strptime(pub_date_str[:10], '%Y-%m-%d')
                if pub_date < cutoff:
                    entry_info['flag'] = 'outdated'
                    entry_info['days_since_publication'] = (datetime.utcnow() - pub_date).days
                    outdated.append(entry_info)
                else:
                    current.append(entry_info)
            except ValueError:
                entry_info['flag'] = 'invalid_date_format'
                outdated.append(entry_info)

    return jsonify({
        'threshold_days': threshold_days,
        'cutoff_date': cutoff.strftime('%Y-%m-%d'),
        'total_checked': len(outdated) + len(current),
        'outdated_count': len(outdated),
        'current_count': len(current),
        'outdated_entries': outdated[:50],  # cap at 50 for response size
        'summary': {
            'missing_date': sum(1 for e in outdated if e.get('flag') == 'missing_date'),
            'outdated': sum(1 for e in outdated if e.get('flag') == 'outdated'),
            'invalid_format': sum(1 for e in outdated if e.get('flag') == 'invalid_date_format'),
        }
    }), 200


# ── FR3.2/FR3.3: Legal Reviewer content management ───────────────────────────

@admin_bp.route('/knowledge-base/entries', methods=['GET'])
@admin_required
def list_kb_entries():
    """List all knowledge base entries with metadata for review."""
    import json

    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    dataset_files = [
        'gbv_family_law_dataset_v2.json', 'criminal_law_dataset.json',
        'civil_law_dataset.json', 'land_law_dataset.json',
        'commercial_law_dataset.json', 'constitutional_law_dataset.json'
    ]

    all_entries = []
    for filename in dataset_files:
        path = os.path.join(data_dir, filename)
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            entries = json.load(f)
        for e in entries:
            all_entries.append({
                'id':                e.get('id'),
                'domain':            e.get('domain'),
                'source_law':        e.get('source_law'),
                'article_reference': e.get('article_reference'),
                'intent':            e.get('intent'),
                'publication_date':  e.get('publication_date'),
                'source_file':       filename,
            })

    domain_filter = request.args.get('domain')
    if domain_filter:
        all_entries = [e for e in all_entries if e.get('domain') == domain_filter]

    return jsonify({
        'total': len(all_entries),
        'entries': all_entries,
        'domains': list({e['domain'] for e in all_entries if e.get('domain')}),
    }), 200


@admin_bp.route('/model/status', methods=['GET'])
@admin_required
def model_status():
    """Return current model status and training metrics (FR4 — model card)."""
    import json

    model_card_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'model_card.json')
    try:
        with open(model_card_path, 'r', encoding='utf-8') as f:
            card = json.load(f)
    except Exception:
        card = {}

    return jsonify({
        'model_name':       card.get('model_name', 'unknown'),
        'fine_tuning':      card.get('fine_tuning', {}),
        'active_mode':      nlp_service.retrieval_engine.mode,
        'total_articles':   len(nlp_service.retrieval_engine.articles),
        'evaluation':       card.get('evaluation', {}),
        'performance':      card.get('performance', {}),
        'training_dataset': card.get('training_dataset', {}),
        'semantic_embeddings': card.get('semantic_embeddings', {}),
    }), 200
