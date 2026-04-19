# Rwanda Legal Chatbot (LCS)

AI-powered legal information system for Rwandan law — enhanced with semantic search, multi-domain coverage, and role-tailored responses.

## 🎯 New Features (v2.0)

### Multi-Domain Legal Coverage
- **6 Legal Domains**: GBV & Family, Criminal, Civil, Land, Commercial, Constitutional
- **99 Legal Entries**: Comprehensive coverage across all major Rwandan laws
- **8 Judicial Decisions**: Case law linked to statutory provisions

### Semantic Search
- **Meaning-based retrieval**: Understands intent, not just keywords
- **Hybrid mode**: Combines semantic + TF-IDF for best results
- **Fast performance**: < 500ms query response time

### Role-Tailored Experience
- **Citizens**: Plain-language explanations
- **Law Students**: Academic depth with statutory references + case law
- **Legal Professionals**: Full statutory text + citations + cross-references

### Document Analysis
- **Upload legal documents**: PDF or TXT (max 5MB)
- **Automatic classification**: Contract, court ruling, statute, petition
- **Clause extraction**: Identifies key legal provisions
- **Law matching**: Links clauses to Rwandan law

### Enhanced Admin Dashboard
- **Domain metrics**: Query volume and ratings by legal domain
- **No-match tracking**: Identifies knowledge gaps
- **Retrieval mode switching**: Semantic, TF-IDF, or Hybrid
- **Baseline evaluation**: Quantifies improvement over keyword search
- **Escalation management**: Track lawyer referrals

## Stack
- **Backend**: Python Flask, SQLAlchemy, JWT, bcrypt, NLTK, scikit-learn, sentence-transformers, PyMuPDF
- **Frontend**: React.js
- **Database**: SQLite (development) / MySQL (production)
- **ML**: Sentence-transformers (all-MiniLM-L6-v2) for semantic search

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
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

### First Run
On first startup, the backend will:
1. Download the embedding model (~91MB)
2. Compute embeddings for 99 legal entries
3. Cache embeddings for fast subsequent queries

This takes 2-3 minutes on first run, then starts instantly.

## Environment Variables (backend/.env)
| Variable | Description |
|---|---|
| `SECRET_KEY` | Flask secret key |
| `JWT_SECRET_KEY` | JWT signing key |
| `OPENAI_API_KEY` | Optional — enables GPT-enhanced responses |
| `MAIL_*` | SMTP config for OTP password reset |
| `GUEST_QUERY_LIMIT` | Max queries for unauthenticated users (default: 3) |

## Features Implemented

### Core Features
- JWT authentication with bcrypt password hashing
- RBAC: Admin, Legal Reviewer, Registered User, Guest
- Account lockout after 5 failed login attempts (15 min)
- OTP-based password reset via email
- Multi-turn chatbot with semantic search
- OpenAI GPT fallback (optional)
- Out-of-scope query detection
- Legal disclaimer on every response
- Response rating (thumbs up/down)
- Escalation to legal professionals
- Guest query limit (3/session)
- Immutable audit log for all sensitive operations

### Enhanced Features (v2.0)
- **Semantic search** with sentence-transformers
- **Multi-domain dataset** (6 legal domains, 99 entries)
- **Law-case matching** (8 judicial decisions)
- **Document analysis** (PDF/TXT upload and analysis)
- **Citation engine** (consistent legal citations)
- **Role-tailored responses** (citizen, law student, lawyer)
- **Domain tracking** (analytics by legal domain)
- **Baseline evaluation** (TF-IDF vs semantic comparison)
- **Quality scoring** (dataset validation and completeness)
- **Retrieval mode switching** (semantic, TF-IDF, hybrid)

## Usage Examples

### As a Citizen
Ask: "What is the punishment for murder in Rwanda?"

Get: Plain-language explanation with penalties in human terms.

### As a Law Student
Ask: "What is the punishment for murder in Rwanda?"

Get: 
- Overview
- Legal provision
- Statutory reference
- Related provisions
- Linked judicial cases

### As a Legal Professional
Ask: "What is the punishment for murder in Rwanda?"

Get:
- Full statutory text
- Complete citation
- Offense classification
- Penalty details
- Cross-references
- Linked judicial cases

### Document Analysis (Students/Lawyers)
1. Upload a legal document (PDF or TXT)
2. Get document type classification
3. See extracted legal clauses
4. View matching Rwandan law provisions

## Admin Dashboard

Access at `/admin` after logging in as admin:

- **Metrics**: Active users, daily queries, rating distribution
- **Domain Analytics**: Query volume and ratings by legal domain
- **User Management**: View, edit, delete users
- **Conversations**: View all chat sessions
- **Escalations**: Manage lawyer referral requests
- **Audit Logs**: Immutable record of all sensitive operations
- **Retrieval Mode**: Switch between semantic, TF-IDF, hybrid
- **Baseline Evaluation**: Run performance comparison

## API Endpoints

### Chat
- `POST /api/chat/query` - Submit a legal query
- `POST /api/chat/rate` - Rate a response
- `POST /api/chat/escalate` - Request lawyer referral
- `GET /api/chat/history/:id` - Get session history
- `POST /api/chat/save/:id` - Save a session
- `GET /api/chat/saved` - List saved sessions

### Document Analysis
- `POST /api/analyze/document` - Analyze a legal document (PDF/TXT)

### Admin
- `GET /api/admin/metrics` - System metrics
- `GET /api/admin/metrics/domains` - Domain-specific metrics
- `GET /api/admin/users` - List users
- `PUT /api/admin/users/:id` - Update user
- `DELETE /api/admin/users/:id` - Delete user
- `GET /api/admin/conversations` - List conversations
- `GET /api/admin/audit-logs` - View audit logs
- `GET /api/admin/escalations` - List escalation requests
- `PUT /api/admin/escalations/:id` - Update escalation status
- `PUT /api/admin/config/retrieval-mode` - Switch retrieval mode
- `GET /api/admin/evaluate/baseline` - Run baseline evaluation

## Dataset Structure

Legal entries include:
- `id`, `domain`, `source_law`, `law_number`, `publication_date`
- `intent`, `user_question`, `simplified_answer`, `legal_answer`
- `article_reference`, `category`, `offense_type`
- `penalty_imprisonment`, `penalty_fine_rwf`, `severity`
- `user_type`, `related_case_ids`, `superseded_by`

Judicial decisions include:
- `id`, `case_name`, `court`, `year`, `domain`
- `holding`, `related_provision_ids`

## Performance

- **Query response**: < 500ms (after first query)
- **Document analysis**: 2-5 seconds
- **Baseline evaluation**: 30-60 seconds
- **Embedding computation**: 2-3 minutes (first run only)

## Evaluation Metrics

The system tracks:
- **MRR** (Mean Reciprocal Rank): How highly the correct answer ranks
- **Recall@5**: Percentage of queries with correct answer in top 5
- **Latency**: Average response time in milliseconds
- **No-match rate**: Percentage of queries with no results

Target performance:
- MRR ≥ 0.60
- Recall@5 ≥ 0.75
- Latency < 500ms
- No-match rate < 15%

## Legal Domains Covered

1. **🛡️ GBV & Family Law** - Gender-based violence, marriage, divorce, custody
2. **⚖️ Criminal Law** - Offenses, penalties, rights of the accused
3. **📋 Civil Law** - Contracts, civil liability, compensation
4. **🏠 Land Law** - Land rights, registration, disputes, inheritance
5. **💼 Commercial Law** - Companies, business, competition
6. **📜 Constitutional Law** - Fundamental rights, government structure

## Academic Context

This system is part of a research study: *"AI-Powered Legal Support and Analysis System for Rwanda"*

Research objectives:
1. Analyze access challenges in manual legal information systems
2. Acquire and prepare multi-domain Rwandan legal datasets
3. Select and implement appropriate ML/NLP algorithms
4. Train and fine-tune models on Rwandan legal texts
5. Deliver a user-friendly intelligent legal chatbot

## Limitations

- **Informational only**: Not a substitute for qualified lawyers or judges
- **Digital data only**: Limited to digitally available Rwandan laws
- **Internet required**: Requires internet and device access
- **AI accuracy**: Inherently limited; always includes legal disclaimer
- **Dataset size**: Currently 99 entries (target: 300+)

## Contributing

To expand the dataset:
1. Add entries to domain JSON files in `backend/app/data/`
2. Follow the schema in `DatasetLoader.REQUIRED_FIELDS`
3. Run validation: `python -c "from app.services.dataset_loader import DatasetLoader; print(DatasetLoader.validate(DatasetLoader.load_all()))"`
4. Restart backend to recompute embeddings

## License

Academic research project - Rwanda Legal Information System

## Support

For technical details, see:
- `IMPLEMENTATION_SUMMARY.md` - Complete implementation details
- `QUICK_START.md` - Testing guide with sample questions
- `.kiro/specs/rwandan-legal-ai-enhancement/requirements.md` - Full requirements
- `.kiro/specs/rwandan-legal-ai-enhancement/design.md` - Technical design
