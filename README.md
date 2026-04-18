# Rwanda Legal Chatbot (LCS)

AI-powered legal information system for Rwandan law — built per the Legal Chatbot SRSD.

## Stack
- **Backend**: Python Flask, SQLAlchemy, JWT, bcrypt, NLTK + TF-IDF (+ optional OpenAI)
- **Frontend**: React.js
- **Database**: MySQL 8.0

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Copy and fill in your environment variables
cp .env.example .env

# Run
python run.py
```

### Frontend
```bash
cd frontend
npm install
npm start
```

### Database
Create a MySQL database named `legal_chatbot`, then update `.env` with your credentials.
Tables are auto-created on first run via SQLAlchemy.

## Environment Variables (backend/.env)
| Variable | Description |
|---|---|
| `SECRET_KEY` | Flask secret key |
| `JWT_SECRET_KEY` | JWT signing key |
| `DB_*` | MySQL connection details |
| `OPENAI_API_KEY` | Optional — enables GPT-enhanced responses |
| `MAIL_*` | SMTP config for OTP password reset |
| `GUEST_QUERY_LIMIT` | Max queries for unauthenticated users (default: 3) |

## Features Implemented
- JWT authentication with bcrypt password hashing
- RBAC: Admin, Legal Reviewer, Registered User, Guest
- Account lockout after 5 failed login attempts (15 min)
- OTP-based password reset via email
- Multi-turn chatbot with TF-IDF semantic search over the GBV dataset
- OpenAI GPT fallback (optional)
- Out-of-scope query detection
- Legal disclaimer on every response
- Response rating (thumbs up/down)
- Escalation to legal professionals
- Guest query limit (3/session)
- Admin dashboard: metrics, user management, conversation logs, audit trail
- Immutable audit log for all sensitive operations
