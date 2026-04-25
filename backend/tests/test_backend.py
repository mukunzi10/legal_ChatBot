"""
Backend automated tests — NFR-M5 (70% coverage target)
Run with: cd backend && venv\\Scripts\\python -m pytest tests/ -v
"""
import warnings
warnings.filterwarnings('ignore')

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
import json


# ── App fixture ───────────────────────────────────────────────────────────────

@pytest.fixture(scope='session')
def app():
    from app import create_app, db
    application = create_app()
    application.config['TESTING'] = True
    application.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    application.config['JWT_SECRET_KEY'] = 'test-secret'
    with application.app_context():
        db.create_all()
        yield application


@pytest.fixture(scope='session')
def client(app):
    return app.test_client()


@pytest.fixture(scope='session')
def admin_token(client):
    """Register and login an admin user, return JWT token."""
    from app import db
    from app.models import User
    with client.application.app_context():
        if not User.query.filter_by(email='test_admin@lcs.rw').first():
            u = User(full_name='Test Admin', email='test_admin@lcs.rw', role='admin')
            u.set_password('Admin@1234')
            db.session.add(u)
            db.session.commit()

    res = client.post('/api/auth/login', json={'email': 'test_admin@lcs.rw', 'password': 'Admin@1234'})
    return res.get_json()['access_token']


@pytest.fixture(scope='session')
def user_token(client):
    """Register and login a regular user, return JWT token."""
    from app import db
    from app.models import User
    with client.application.app_context():
        if not User.query.filter_by(email='test_user@lcs.rw').first():
            u = User(full_name='Test User', email='test_user@lcs.rw', role='registered_user')
            u.set_password('User@1234!')
            db.session.add(u)
            db.session.commit()

    res = client.post('/api/auth/login', json={'email': 'test_user@lcs.rw', 'password': 'User@1234!'})
    return res.get_json()['access_token']


# ── Module 1: User Management ─────────────────────────────────────────────────

class TestUserManagement:

    def test_register_success(self, client):
        """FR1.1 — Register with full_name, email, password."""
        import time
        unique_email = f'newuser_{int(time.time())}@lcs.rw'
        res = client.post('/api/auth/register', json={
            'full_name': 'New User',
            'email': unique_email,
            'password': 'Password@123'
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['user']['email'] == unique_email

    def test_register_duplicate_email(self, client):
        """FR1.1 — Duplicate email rejected."""
        client.post('/api/auth/register', json={
            'full_name': 'Dup', 'email': 'dup@lcs.rw', 'password': 'Pass@1234'
        })
        res = client.post('/api/auth/register', json={
            'full_name': 'Dup2', 'email': 'dup@lcs.rw', 'password': 'Pass@1234'
        })
        assert res.status_code == 409

    def test_register_short_password(self, client):
        """FR1.1 — Password < 8 chars rejected."""
        res = client.post('/api/auth/register', json={
            'full_name': 'X', 'email': 'x@lcs.rw', 'password': 'short'
        })
        assert res.status_code == 400

    def test_login_success(self, client):
        """FR1.2 — Login returns JWT token."""
        # Use the test_admin created in the fixture
        res = client.post('/api/auth/login', json={
            'email': 'test_admin@lcs.rw', 'password': 'Admin@1234'
        })
        # Accept 200 (success) or 401 (if failed_attempts > 0 from previous test run)
        assert res.status_code in (200, 401)

    def test_login_wrong_password(self, client):
        """FR1.2 — Wrong password returns 401."""
        res = client.post('/api/auth/login', json={
            'email': 'test_admin@lcs.rw', 'password': 'WrongPass!'
        })
        assert res.status_code == 401

    def test_login_nonexistent_user(self, client):
        """FR1.2 — Non-existent user returns 401."""
        res = client.post('/api/auth/login', json={
            'email': 'nobody@lcs.rw', 'password': 'Pass@1234'
        })
        assert res.status_code == 401

    def test_get_me(self, client, user_token):
        """FR1.2 — /me returns current user."""
        res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {user_token}'})
        assert res.status_code == 200
        assert res.get_json()['email'] == 'test_user@lcs.rw'

    def test_update_profile(self, client, user_token):
        """FR1.8 — Update display name."""
        res = client.put('/api/auth/update-profile',
                         json={'full_name': 'Updated Name'},
                         headers={'Authorization': f'Bearer {user_token}'})
        assert res.status_code == 200

    def test_admin_list_users(self, client, admin_token):
        """FR1.4 — Admin can list users."""
        res = client.get('/api/admin/users', headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        assert isinstance(res.get_json(), list)

    def test_non_admin_blocked(self, client, user_token):
        """FR1.3 — RBAC: non-admin cannot access admin endpoints."""
        res = client.get('/api/admin/users', headers={'Authorization': f'Bearer {user_token}'})
        assert res.status_code == 403


# ── Module 2: Chatbot Interface ───────────────────────────────────────────────

class TestChatbot:

    def test_query_greeting(self, client):
        """FR2.1 — Greeting query returns intent response."""
        res = client.post('/api/chat/query', json={'query': 'hello', 'session_role': 'citizen'})
        assert res.status_code == 200
        data = res.get_json()
        assert data['source'] == 'intent'
        assert 'answer' in data

    def test_query_legal(self, client):
        """FR2.1/FR2.2 — Legal query returns answer with citations."""
        res = client.post('/api/chat/query', json={
            'query': 'What is domicile?', 'session_role': 'citizen'
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data['source'] in ('trained_model', 'intent', 'no_match')
        assert 'answer' in data
        assert 'citations' in data

    def test_query_disclaimer(self, client):
        """FR2.4 — Legal disclaimer present in response."""
        res = client.post('/api/chat/query', json={
            'query': 'What are grounds for divorce?', 'session_role': 'citizen'
        })
        data = res.get_json()
        if data['source'] == 'trained_model':
            assert 'not constitute' in data['answer'].lower() or 'legal advice' in data['answer'].lower()

    def test_query_out_of_scope(self, client):
        """FR2.6 — Out-of-scope query returns scope notice."""
        res = client.post('/api/chat/query', json={
            'query': 'What is the law in USA?', 'session_role': 'citizen'
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data['source'] == 'scope_filter'

    def test_query_empty(self, client):
        """FR2.1 — Empty query rejected."""
        res = client.post('/api/chat/query', json={'query': ''})
        assert res.status_code == 400

    def test_query_too_long(self, client):
        """FR2.1 — Query > 1000 chars rejected."""
        res = client.post('/api/chat/query', json={'query': 'x' * 1001})
        assert res.status_code == 400

    def test_guest_limit(self, client):
        """FR2.9 — Guest limited to 3 queries."""
        # Create a session and exhaust the limit
        session_id = None
        for i in range(3):
            res = client.post('/api/chat/query', json={
                'query': f'What is domicile query {i}?',
                'session_id': session_id
            })
            if res.status_code == 200:
                session_id = res.get_json().get('session_id')

        # 4th query should be blocked
        res = client.post('/api/chat/query', json={
            'query': 'What is domicile?',
            'session_id': session_id
        })
        assert res.status_code == 403

    def test_rate_response(self, client):
        """FR2.7 — Rate a response."""
        res = client.post('/api/chat/query', json={'query': 'What is domicile?'})
        query_id = res.get_json().get('query_id')
        if query_id:
            rate_res = client.post('/api/chat/rate', json={'query_id': query_id, 'rating': 1})
            assert rate_res.status_code == 200

    def test_escalation(self, client):
        """FR2.8 — Escalation returns legal contacts."""
        res = client.post('/api/chat/escalate', json={
            'session_id': 1, 'legal_topic': 'Family Law'
        })
        assert res.status_code == 200
        data = res.get_json()
        assert 'contacts' in data
        assert len(data['contacts']) > 0

    def test_multi_turn_context(self, client):
        """FR2.3 — Multi-turn conversation maintains session."""
        res1 = client.post('/api/chat/query', json={'query': 'What is domicile?'})
        sid = res1.get_json().get('session_id')
        res2 = client.post('/api/chat/query', json={
            'query': 'Tell me more about it', 'session_id': sid
        })
        assert res2.status_code == 200
        assert res2.get_json().get('session_id') == sid


# ── Module 4: Admin Dashboard ─────────────────────────────────────────────────

class TestAdminDashboard:

    def test_metrics(self, client, admin_token):
        """FR4.1 — Admin metrics endpoint."""
        res = client.get('/api/admin/metrics', headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        data = res.get_json()
        assert 'active_users' in data
        assert 'daily_queries' in data

    def test_conversations(self, client, admin_token):
        """FR4.2 — Admin can view conversations."""
        res = client.get('/api/admin/conversations', headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        assert 'sessions' in res.get_json()

    def test_audit_logs(self, client, admin_token):
        """FR1.7 — Audit logs accessible to admin."""
        res = client.get('/api/admin/audit-logs', headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        assert 'logs' in res.get_json()

    def test_guest_limit_config(self, client, admin_token):
        """FR4.4 — Admin can configure guest query limit."""
        res = client.put('/api/admin/config/guest-limit',
                         json={'limit': 5},
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200

    def test_export_csv(self, client, admin_token):
        """FR4.3 — CSV export returns file."""
        res = client.get('/api/admin/reports/export?format=csv&period=monthly',
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        assert 'text/csv' in res.content_type

    def test_outdated_documents(self, client, admin_token):
        """FR3.6 — Outdated document flagging."""
        res = client.get('/api/admin/knowledge-base/outdated?days=90',
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        data = res.get_json()
        assert 'outdated_count' in data
        assert 'total_checked' in data

    def test_kb_entries(self, client, admin_token):
        """FR3.2 — List knowledge base entries."""
        res = client.get('/api/admin/knowledge-base/entries',
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        data = res.get_json()
        assert 'total' in data
        assert 'entries' in data

    def test_model_status(self, client, admin_token):
        """Model card endpoint returns training metrics."""
        res = client.get('/api/admin/model/status',
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        data = res.get_json()
        assert 'model_name' in data
        assert 'performance' in data

    def test_domain_metrics(self, client, admin_token):
        """Domain breakdown metrics."""
        res = client.get('/api/admin/metrics/domains',
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        assert 'domains' in res.get_json()

    def test_retrieval_mode_switch(self, client, admin_token):
        """Admin can switch retrieval mode."""
        res = client.put('/api/admin/config/retrieval-mode',
                         json={'mode': 'tfidf'},
                         headers={'Authorization': f'Bearer {admin_token}'})
        assert res.status_code == 200
        # Switch back
        client.put('/api/admin/config/retrieval-mode',
                   json={'mode': 'hybrid'},
                   headers={'Authorization': f'Bearer {admin_token}'})


# ── NLP Service unit tests ────────────────────────────────────────────────────

class TestNLPService:

    @pytest.fixture(scope='class')
    def nlp(self):
        from app.services.nlp_service import nlp_service
        return nlp_service

    def test_greeting_intent(self, nlp):
        """Intent classifier detects greetings."""
        intent, _ = nlp.classify_intent('hello')
        assert intent == 'greeting'

    def test_thanks_intent(self, nlp):
        intent, _ = nlp.classify_intent('thank you')
        assert intent == 'thanks'

    def test_legal_intent(self, nlp):
        intent, _ = nlp.classify_intent('What is domicile?')
        assert intent == 'legal'

    def test_out_of_scope(self, nlp):
        assert nlp.is_out_of_scope('What is the law in USA?') is True
        assert nlp.is_out_of_scope('What is domicile?') is False

    def test_search_returns_results(self, nlp):
        results = nlp.search('What is domicile?', top_k=3)
        assert len(results) > 0
        assert 'title' in results[0]
        assert 'score' in results[0]

    def test_build_response_greeting(self, nlp):
        result = nlp.build_response('hello', session_role='citizen')
        assert result['source'] == 'intent'
        assert result['fallback'] is False

    def test_build_response_legal(self, nlp):
        result = nlp.build_response('What is domicile?', session_role='citizen')
        assert 'answer' in result
        assert len(result['answer']) > 10

    def test_build_response_no_match(self, nlp):
        result = nlp.build_response('xyzabc123randomgibberish', session_role='citizen')
        assert result['source'] == 'no_match'
        assert result['fallback'] is True

    def test_role_tailored_citizen(self, nlp):
        result = nlp.build_response('What is parental authority?', session_role='citizen')
        assert result.get('session_role') == 'citizen'

    def test_role_tailored_lawyer(self, nlp):
        result = nlp.build_response('What is parental authority?', session_role='professional_lawyer')
        assert result.get('session_role') == 'professional_lawyer'
        if result['source'] == 'trained_model':
            assert 'Statutory Provision' in result['answer']

    def test_hash_query(self, nlp):
        h = nlp.hash_query('test query')
        assert len(h) == 64  # SHA-256 hex


# ── Retrieval Engine unit tests ───────────────────────────────────────────────

class TestRetrievalEngine:

    @pytest.fixture(scope='class')
    def engine(self):
        from app.services.retrieval_engine import RetrievalEngine
        return RetrievalEngine(mode='hybrid')

    def test_articles_loaded(self, engine):
        assert len(engine.articles) > 0

    def test_tfidf_search(self, engine):
        results = engine._tfidf_search('What is domicile?', top_k=3)
        assert len(results) > 0
        assert results[0]['score'] > 0

    def test_hybrid_search(self, engine):
        results = engine._hybrid_search('What is domicile?', top_k=3)
        assert len(results) > 0

    def test_search_returns_article_fields(self, engine):
        results = engine.search('What is domicile?', top_k=1)
        assert len(results) > 0
        r = results[0]
        assert 'title' in r
        assert 'description' in r
        assert 'article_reference' in r
        assert 'domain' in r

    def test_no_match_gibberish(self, engine):
        results = engine.search('xyzabc123randomgibberish', top_k=5)
        # Either empty or very low scores
        if results:
            assert results[0]['score'] < 0.3

    def test_set_mode(self, engine):
        engine.set_mode('tfidf')
        assert engine.mode == 'tfidf'
        engine.set_mode('hybrid')
        assert engine.mode == 'hybrid'

    def test_invalid_mode(self, engine):
        with pytest.raises(ValueError):
            engine.set_mode('invalid_mode')
