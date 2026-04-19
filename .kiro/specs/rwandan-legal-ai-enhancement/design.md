# Design Document — Rwanda Legal AI Enhancement

## Overview

This document describes the technical design for enhancing the Rwanda Legal Chatbot to achieve the five academic objectives: multi-domain dataset expansion, semantic search with ML embeddings, law-case matching, model evaluation/fine-tuning, and a user-friendly role-tailored interface.

The existing system uses TF-IDF over a single GBV/family law JSON dataset. This design replaces the retrieval core with a hybrid semantic + TF-IDF engine, expands the dataset to 6 law domains, adds document analysis, enriches citations, and improves the admin dashboard with domain analytics.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     React Frontend                       │
│  Chat.jsx  │  Admin.jsx  │  DocumentAnalyzer.jsx         │
│  RoleResponse.jsx  │  SuggestedQuestions.jsx             │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP/REST
┌────────────────────────▼────────────────────────────────┐
│                    Flask Backend                          │
│  /api/chat   /api/admin   /api/analyze   /api/evaluate   │
└──────┬──────────────┬──────────────┬────────────────────┘
       │              │              │
┌──────▼──────┐ ┌─────▼──────┐ ┌────▼──────────────────┐
│ NLP Service │ │ Admin Svc  │ │  Document Analyzer Svc │
│ - Retrieval │ │ - Metrics  │ │  - PDF/TXT extraction  │
│   Engine    │ │ - Dataset  │ │  - Classification      │
│ - Citation  │ │   CRUD     │ │  - Clause matching     │
│   Engine    │ │ - Eval     │ └───────────────────────┘
│ - Role      │ └────────────┘
│   Adapter   │
│ - Law-Case  │
│   Matcher   │
└──────┬──────┘
       │
┌──────▼──────────────────────────────────────────────────┐
│              Legal Dataset (JSON + embeddings cache)     │
│  gbv_family_law_dataset_v2.json  (existing)              │
│  criminal_law_dataset.json       (new)                   │
│  civil_law_dataset.json          (new)                   │
│  land_law_dataset.json           (new)                   │
│  commercial_law_dataset.json     (new)                   │
│  constitutional_law_dataset.json (new)                   │
│  judicial_decisions.json         (new)                   │
│  embeddings_cache.npy            (computed at startup)   │
└─────────────────────────────────────────────────────────┘
```

---

## Component Design

### 1. RetrievalEngine (replaces direct TF-IDF in NLPService)

**File:** `backend/app/services/retrieval_engine.py`

```python
class RetrievalEngine:
    mode: str  # 'semantic' | 'tfidf' | 'hybrid'
    
    def search(query: str, top_k=5) -> list[dict]
    def _semantic_search(query: str, top_k: int) -> list[dict]
    def _tfidf_search(query: str, top_k: int) -> list[dict]
    def _hybrid_search(query: str, top_k: int) -> list[dict]
    def set_mode(mode: str) -> None
```

- Semantic search uses `sentence-transformers/all-MiniLM-L6-v2` (runs locally, no API key needed)
- Embeddings pre-computed at startup and cached to `embeddings_cache.npy`
- Falls back to TF-IDF if sentence-transformers not installed
- Hybrid: weighted sum (0.4 × TF-IDF score + 0.6 × cosine similarity)

### 2. CitationEngine

**File:** `backend/app/services/citation_engine.py`

```python
class CitationEngine:
    def format_citations(results: list[dict]) -> list[dict]
    def format_single(item: dict) -> dict
    # Returns: {id, article, law, law_number, publication_year, verified}
    # Format: "Law Name No. X/YYYY, Article N (YYYY)"
```

### 3. LawCaseMatcher

**File:** `backend/app/services/law_case_matcher.py`

```python
class LawCaseMatcher:
    def get_cases(provision: dict, role: str) -> list[dict]
    # Returns [] for citizen role
    # Returns up to 3 cases for law_student / professional_lawyer
    # Each case: {case_name, court, year, holding}
```

### 4. DocumentAnalyzer

**File:** `backend/app/services/document_analyzer.py`

```python
class DocumentAnalyzer:
    def analyze(file_bytes: bytes, filename: str, role: str) -> dict
    def _extract_text(file_bytes, filename) -> str
    def _classify_document(text: str) -> tuple[str, float]
    def _extract_clauses(text: str) -> list[str]
    def _match_clauses(clauses: list[str]) -> list[dict]
```

### 5. BaselineEvaluator

**File:** `backend/app/services/baseline_evaluator.py`

```python
class BaselineEvaluator:
    def run(eval_set_path: str) -> dict
    # Returns: {tfidf: {mrr, recall_at_5, latency_ms, no_match_rate},
    #           semantic: {mrr, recall_at_5, latency_ms, no_match_rate},
    #           delta: {...}}
```

### 6. DatasetLoader (replaces direct JSON load)

**File:** `backend/app/services/dataset_loader.py`

```python
class DatasetLoader:
    def load_all() -> list[dict]          # loads all domain files
    def validate(entries) -> dict         # schema validation report
    def get_quality_score(entries) -> float
```

---

## Data Models

### Extended Legal Dataset Entry Schema

```json
{
  "id": "string (unique)",
  "domain": "gbv|criminal|civil|land|commercial|constitutional",
  "source_law": "string",
  "law_number": "string",
  "publication_date": "YYYY-MM-DD",
  "source_url": "string",
  "intent": "string",
  "user_question": "string",
  "simplified_answer": "string",
  "legal_answer": "string",
  "article_reference": "string",
  "category": "string",
  "offense_type": "string|null",
  "penalty_imprisonment": "string|null",
  "penalty_fine_rwf": "string|null",
  "severity": "Very High|High|Medium|Low-Medium|null",
  "user_type": "citizen|law_student|legal_professional|all",
  "related_case_ids": ["string"],
  "superseded_by": "string|null"
}
```

### Judicial Decision Entry Schema

```json
{
  "id": "string",
  "case_name": "string",
  "court": "string",
  "year": "integer",
  "domain": "string",
  "holding": "string (one sentence)",
  "related_provision_ids": ["string"]
}
```

### New DB Models

**QueryLog** — add `domain` and `retrieval_source` columns:
```python
domain           = db.Column(db.String(50), nullable=True)
retrieval_source = db.Column(db.String(20), nullable=True)  # 'semantic'|'tfidf'|'hybrid'|'no_match'
```

**EscalationRequest** — add `legal_domain` column:
```python
legal_domain = db.Column(db.String(50), nullable=True)
```

---

## API Design

### New Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/analyze/document` | Upload and analyze a legal document |
| GET | `/api/admin/metrics/domains` | Query volume + ratings by domain |
| GET | `/api/admin/evaluate/baseline` | Run baseline comparison report |
| PUT | `/api/admin/config/retrieval-mode` | Switch retrieval mode live |
| GET | `/api/admin/escalations` | List escalation requests with status |
| PUT | `/api/admin/escalations/<id>` | Update escalation status |

### Modified Endpoints

**POST `/api/chat/query`** — response now includes:
```json
{
  "domain": "criminal",
  "retrieval_source": "semantic",
  "cases": [...],
  "disclaimer": "This information is not certified legal advice."
}
```

**POST `/api/chat/escalate`** — now records `legal_domain` from last query result.

---

## Frontend Component Design

### New Components

**`DocumentAnalyzer.jsx`** — upload widget for law students and lawyers:
- File drag-and-drop or click-to-upload (PDF/TXT, max 5MB)
- Shows document type classification + confidence
- Lists extracted clauses with matched Rwandan law provisions
- Only shown when `sessionRole` is `law_student` or `professional_lawyer`

**`DomainBadge.jsx`** — small pill showing the legal domain of a response:
- e.g. `⚖️ Criminal Law`, `🏠 Land Law`, `👨‍👩‍👧 Family Law`

**`CaseCard.jsx`** — displays a linked judicial decision:
- Case name, court, year, one-sentence holding
- Only rendered for `law_student` and `professional_lawyer` roles

### Modified Components

**`Chat.jsx`**:
- Add domain badge below each bot response
- Add disclaimer text below each bot response
- Add document upload button in input bar (role-gated)
- Show `CaseCard` components when cases are returned

**`RoleResponse.jsx`**:
- Add rendering support for `**Cases**` section with `CaseCard`
- Add domain-specific colour coding per section header

**`SuggestedQuestions.jsx`**:
- Expand question pools to cover all 6 law domains per role

**`Admin.jsx`**:
- Add "Domains" tab showing query volume + rating per domain
- Add "Escalations" tab with status management
- Add retrieval mode toggle (semantic / tfidf / hybrid)
- Add no-match rate indicator with highlight when > 20%

---

## Dataset Files to Create

```
backend/app/data/
  gbv_family_law_dataset_v2.json        (existing — keep)
  criminal_law_dataset.json             (new — Penal Code)
  civil_law_dataset.json                (new — civil liability)
  land_law_dataset.json                 (new — Land Law 43/2013)
  commercial_law_dataset.json           (new — Company Law)
  constitutional_law_dataset.json       (new — Constitution 2003)
  judicial_decisions.json               (new — 20+ case summaries)
  evaluation_set.json                   (new — 50 labelled Q&A pairs)
```

---

## Migration

New migration `0004_add_domain_to_query_logs.py`:
```python
# Adds: query_logs.domain, query_logs.retrieval_source
# Adds: escalation_requests.legal_domain
```

---

## Dependencies to Add

```
# backend/requirements.txt additions
sentence-transformers>=2.2.0   # semantic embeddings
PyMuPDF>=1.23.0                # PDF text extraction (fitz)
```

---

## Evaluation & Model Selection

The `BaselineEvaluator` runs against `evaluation_set.json` (50 labelled Q&A pairs) and reports:

| Metric | TF-IDF Baseline | Target (Semantic/Hybrid) |
|--------|----------------|--------------------------|
| MRR | measured | ≥ 0.60 |
| Recall@5 | measured | ≥ 0.75 |
| Avg latency | measured | < 500ms |
| No-match rate | measured | < 15% |

Selected model: `sentence-transformers/all-MiniLM-L6-v2`
- 22M parameters, runs on CPU, ~80ms per query
- Strong performance on short legal Q&A
- No API key required — fully local
