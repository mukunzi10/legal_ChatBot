from flask import Blueprint, request, jsonify, session
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request, get_jwt
from datetime import datetime
from app import db
from app.models import ChatSession, QueryLog, EscalationRequest
from app.services.nlp_service import nlp_service
import os

chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

GUEST_LIMIT = int(os.getenv('GUEST_QUERY_LIMIT', 3))

# In-memory conversation history per session {session_id: [turns]}
_conversation_history = {}


def _get_or_create_session(user_id=None, is_guest=False, session_role='citizen'):
    chat_session = ChatSession(user_id=user_id, is_guest=is_guest, session_role=session_role)
    db.session.add(chat_session)
    db.session.commit()
    return chat_session


@chat_bp.route('/query', methods=['POST'])
def query():
    data = request.get_json()
    query_text = data.get('query', '').strip()
    session_id = data.get('session_id')
    session_role = data.get('session_role', 'citizen')

    if session_role not in ('citizen', 'law_student', 'professional_lawyer'):
        session_role = 'citizen'

    if not query_text:
        return jsonify({'error': 'Query cannot be empty'}), 400
    if len(query_text) > 1000:
        return jsonify({'error': 'Query exceeds maximum length of 1000 characters'}), 400

    # Determine user identity
    user_id = None
    role = 'guest'
    try:
        verify_jwt_in_request(optional=True)
        claims = get_jwt()
        if claims:
            user_id = int(get_jwt_identity())
            role = claims.get('role', 'registered_user')
    except Exception:
        pass

    is_guest = user_id is None

    # Get or create chat session
    if session_id:
        chat_session = ChatSession.query.get(session_id)
        if not chat_session:
            chat_session = _get_or_create_session(user_id, is_guest, session_role)
    else:
        chat_session = _get_or_create_session(user_id, is_guest, session_role)

    # Enforce guest query limit
    if is_guest and chat_session.query_count >= GUEST_LIMIT:
        return jsonify({
            'error': 'Guest query limit reached. Please register for unlimited access.',
            'require_registration': True
        }), 403

    # Get conversation history for multi-turn context
    history = _conversation_history.get(chat_session.session_id, [])

    # Use session's stored role (consistent across multi-turn)
    active_role = chat_session.session_role or session_role

    # Process query
    result = nlp_service.build_response(query_text, history, session_role=active_role)

    # Update conversation history (keep last 10 turns per FR2.3)
    history.append({'role': 'user', 'content': query_text})
    history.append({'role': 'assistant', 'content': result['answer']})
    _conversation_history[chat_session.session_id] = history[-20:]  # 10 turns = 20 messages

    # Log query
    query_log = QueryLog(
        session_id=chat_session.session_id,
        query_text=query_text if not is_guest else None,
        query_text_hashed=nlp_service.hash_query(query_text),
        response_summary=result['answer'][:500],
        citations=str(result.get('citations', [])),
        domain=result.get('domain'),
        retrieval_source=result.get('retrieval_source'),
    )
    db.session.add(query_log)
    chat_session.query_count += 1
    db.session.commit()

    return jsonify({
        'session_id': chat_session.session_id,
        'query_id': query_log.query_id,
        'answer': result['answer'],
        'legal_answer': result.get('legal_answer'),
        'citations': result.get('citations', []),
        'cases': result.get('cases', []),
        'source': result.get('source'),
        'fallback': result.get('fallback', False),
        'domain': result.get('domain'),
        'domain_label': result.get('domain_label'),
        'retrieval_source': result.get('retrieval_source'),
        'session_role': active_role,
        'role_label': result.get('role_label'),
        'queries_remaining': None if not is_guest else max(0, GUEST_LIMIT - chat_session.query_count)
    }), 200


@chat_bp.route('/rate', methods=['POST'])
def rate_response():
    data = request.get_json()
    query_id = data.get('query_id')
    rating = data.get('rating')  # 1 or -1

    if rating not in [1, -1]:
        return jsonify({'error': 'Rating must be 1 (up) or -1 (down)'}), 400

    log = QueryLog.query.get(query_id)
    if not log:
        return jsonify({'error': 'Query not found'}), 404

    log.rating = rating
    db.session.commit()
    return jsonify({'message': 'Rating recorded'}), 200


@chat_bp.route('/escalate', methods=['POST'])
def escalate():
    data = request.get_json()
    session_id = data.get('session_id')
    legal_topic = data.get('legal_topic', 'General')

    user_id = None
    try:
        verify_jwt_in_request(optional=True)
        user_id = int(get_jwt_identity()) if get_jwt_identity() else None
    except Exception:
        pass

    escalation = EscalationRequest(
        session_id=session_id,
        user_id=user_id,
        legal_topic=legal_topic,
        legal_domain=data.get('legal_domain')
    )
    db.session.add(escalation)
    db.session.commit()

    return jsonify({
        'message': 'Escalation request submitted.',
        'contacts': [
            {'name': 'Rwanda Bar Association', 'phone': '+250 788 300 000', 'website': 'https://rba.org.rw'},
            {'name': 'Legal Aid Forum Rwanda', 'phone': '+250 788 200 000', 'website': 'https://legalaidforum.org.rw'}
        ]
    }), 200


@chat_bp.route('/history/<int:session_id>', methods=['GET'])
@jwt_required()
def get_history(session_id):
    user_id = int(get_jwt_identity())
    claims = get_jwt()
    role = claims.get('role')

    chat_session = ChatSession.query.get_or_404(session_id)

    # Users can only see their own history; admins see all
    if role != 'admin' and chat_session.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    logs = [q.to_dict(include_query=True) for q in chat_session.queries]
    return jsonify({'session': chat_session.to_dict(), 'queries': logs}), 200


@chat_bp.route('/save/<int:session_id>', methods=['POST'])
@jwt_required()
def save_session(session_id):
    """Bookmark a session for future reference."""
    user_id = int(get_jwt_identity())
    chat_session = ChatSession.query.get_or_404(session_id)

    # Check if session belongs to this user (not a guest session)
    if chat_session.is_guest:
        return jsonify({'error': 'Cannot save guest sessions'}), 403
    
    if chat_session.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    if len(title) > 200:
        return jsonify({'error': 'Title cannot exceed 200 characters'}), 400

    # Auto-generate title from first query if not provided
    if not title and chat_session.queries:
        first_q = chat_session.queries[0].query_text or ''
        title = first_q[:80] + ('...' if len(first_q) > 80 else '')
    if not title:
        title = f"Session {session_id} — {chat_session.started_at.strftime('%b %d, %Y')}"

    chat_session.is_saved = True
    chat_session.title = title
    chat_session.saved_at = datetime.utcnow()
    db.session.commit()

    return jsonify({'message': 'Session saved', 'session': chat_session.to_dict()}), 200


@chat_bp.route('/save/<int:session_id>', methods=['DELETE'])
@jwt_required()
def unsave_session(session_id):
    """Remove a session from saved references."""
    user_id = int(get_jwt_identity())
    chat_session = ChatSession.query.get_or_404(session_id)

    if chat_session.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    chat_session.is_saved = False
    chat_session.title = None
    chat_session.saved_at = None
    db.session.commit()

    return jsonify({'message': 'Session removed from saved'}), 200


@chat_bp.route('/save/<int:session_id>', methods=['PUT'])
@jwt_required()
def rename_session(session_id):
    """Rename a saved session."""
    user_id = int(get_jwt_identity())
    chat_session = ChatSession.query.get_or_404(session_id)

    if chat_session.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'Title cannot be empty'}), 400

    chat_session.title = title
    db.session.commit()
    return jsonify({'message': 'Session renamed', 'session': chat_session.to_dict()}), 200


@chat_bp.route('/saved', methods=['GET'])
@jwt_required()
def list_saved():
    """List all saved sessions for the current user."""
    user_id = int(get_jwt_identity())
    sessions = (
        ChatSession.query
        .filter_by(user_id=user_id, is_saved=True)
        .order_by(ChatSession.saved_at.desc())
        .all()
    )
    result = []
    for s in sessions:
        s_dict = s.to_dict()
        # Include first query as preview
        if s.queries:
            s_dict['preview'] = (s.queries[0].query_text or '')[:100]
        result.append(s_dict)
    return jsonify(result), 200


@chat_bp.route('/article/<article_id>', methods=['GET'])
def get_article(article_id):
    """Return full article content by article_number or id for citation popup."""
    from app.services.nlp_service import nlp_service

    articles = nlp_service.retrieval_engine.articles
    article_id_decoded = article_id.strip()

    # Search by article_number, id, or article_reference
    match = None
    for a in articles:
        if (str(a.get('article_number', '')) == article_id_decoded or
            str(a.get('id', '')) == article_id_decoded or
            article_id_decoded in str(a.get('article_reference', ''))):
            match = a
            break

    if not match:
        # Fuzzy: partial match on title
        q = article_id_decoded.lower()
        for a in articles:
            if q in a.get('title', '').lower() or q in a.get('description', '').lower():
                match = a
                break

    if not match:
        return jsonify({'error': 'Article not found', 'article_id': article_id_decoded}), 404

    return jsonify({
        'article_number':   match.get('article_number', ''),
        'title':            match.get('title', ''),
        'description':      match.get('description', ''),
        'law_name':         match.get('law_name', match.get('source_law', '')),
        'publication_year': match.get('publication_date', '')[:4] if match.get('publication_date') else '',
        'legal_answer':     match.get('legal_answer', ''),
        'simplified_answer':match.get('simplified_answer', ''),
        'domain':           match.get('domain', ''),
        'source':           match.get('source', ''),
    }), 200
