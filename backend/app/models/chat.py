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
    query_text_hashed = db.Column(db.String(255))  # hashed for anonymization
    query_text = db.Column(db.Text)                # stored for admin QA only
    response_summary = db.Column(db.Text)
    citations = db.Column(db.Text)
    rating = db.Column(db.SmallInteger, nullable=True)  # 1=up, -1=down, NULL=unrated
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, include_query=False):
        data = {
            'query_id': self.query_id,
            'query_text': self.query_text if include_query else None,
            'response_summary': self.response_summary,
            'citations': self.citations,
            'rating': self.rating,
            'timestamp': self.timestamp.isoformat()
        }
        return data


class EscalationRequest(db.Model):
    __tablename__ = 'escalation_requests'

    request_id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.session_id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    legal_topic = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Enum('pending', 'referred', 'closed'), default='pending')
