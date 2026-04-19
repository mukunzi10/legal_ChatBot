from app import db
from datetime import datetime

class ChatSession(db.Model):
    __tablename__ = 'chat_sessions'

    SESSION_ROLES = ('citizen', 'law_student', 'professional_lawyer')

    session_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime, nullable=True)
    query_count = db.Column(db.Integer, default=0)
    is_guest = db.Column(db.Boolean, default=False)
    session_role = db.Column(
        db.Enum('citizen', 'law_student', 'professional_lawyer'),
        nullable=True, default='citizen'
    )
    # Reference storage fields
    is_saved = db.Column(db.Boolean, default=False)
    title = db.Column(db.String(200), nullable=True)
    saved_at = db.Column(db.DateTime, nullable=True)

    queries = db.relationship('QueryLog', backref='session', lazy=True)

    def to_dict(self):
        return {
            'session_id': self.session_id,
            'started_at': self.started_at.isoformat(),
            'ended_at': self.ended_at.isoformat() if self.ended_at else None,
            'query_count': self.query_count,
            'is_guest': self.is_guest,
            'session_role': self.session_role,
            'is_saved': self.is_saved,
            'title': self.title,
            'saved_at': self.saved_at.isoformat() if self.saved_at else None
        }


class QueryLog(db.Model):
    __tablename__ = 'query_logs'

    query_id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.session_id'), nullable=False)
    query_text_hashed = db.Column(db.String(255))
    query_text = db.Column(db.Text)
    response_summary = db.Column(db.Text)
    citations = db.Column(db.Text)
    rating = db.Column(db.SmallInteger, nullable=True)  # 1=up, -1=down, NULL=unrated
    domain = db.Column(db.String(50), nullable=True)
    retrieval_source = db.Column(db.String(20), nullable=True)  # semantic|tfidf|hybrid|no_match
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, include_query=False):
        data = {
            'query_id': self.query_id,
            'query_text': self.query_text if include_query else None,
            'response_summary': self.response_summary,
            'citations': self.citations,
            'rating': self.rating,
            'domain': self.domain,
            'retrieval_source': self.retrieval_source,
            'timestamp': self.timestamp.isoformat()
        }
        return data


class EscalationRequest(db.Model):
    __tablename__ = 'escalation_requests'

    request_id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.session_id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    legal_topic = db.Column(db.String(255))
    legal_domain = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Enum('pending', 'referred', 'closed'), default='pending')
    referred_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'request_id': self.request_id,
            'session_id': self.session_id,
            'user_id': self.user_id,
            'legal_topic': self.legal_topic,
            'legal_domain': self.legal_domain,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'referred_at': self.referred_at.isoformat() if self.referred_at else None,
            'closed_at': self.closed_at.isoformat() if self.closed_at else None,
        }
