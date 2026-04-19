# Implementation Tasks

## Task List

- [x] 1. Expand Legal Dataset to Multi-Domain Coverage
  - [x] 1.1 Create criminal law dataset (Penal Code entries, min 50 entries)
  - [x] 1.2 Create civil law dataset (civil liability and contracts, min 40 entries)
  - [x] 1.3 Create land law dataset (Land Law No. 43/2013, min 40 entries)
  - [x] 1.4 Create commercial law dataset (Company Law, min 30 entries)
  - [x] 1.5 Create constitutional law dataset (Constitution 2003, min 30 entries)
  - [x] 1.6 Create judicial decisions dataset (min 20 case summaries)
  - [x] 1.7 Create evaluation set (50 labelled Q&A pairs across all domains)
  - [x] 1.8 Create DatasetLoader service that merges all domain files and validates schema

- [x] 2. Implement Semantic Search Retrieval Engine
  - [x] 2.1 Add sentence-transformers and PyMuPDF to requirements.txt
  - [x] 2.2 Create RetrievalEngine service with semantic, tfidf, and hybrid modes
  - [x] 2.3 Implement embedding cache (pre-compute at startup, persist to .npy file)
  - [x] 2.4 Integrate RetrievalEngine into NLPService replacing direct TF-IDF calls
  - [x] 2.5 Add retrieval_mode config parameter readable from environment variable

- [x] 3. Implement Citation Engine
  - [x] 3.1 Create CitationEngine service with standardised citation formatting
  - [x] 3.2 Add verified field based on source_url presence in dataset entry
  - [x] 3.3 Integrate CitationEngine into NLPService build_response
  - [x] 3.4 Update chat query API response to include structured citation objects

- [x] 4. Implement Law-Case Matcher
  - [x] 4.1 Create LawCaseMatcher service that reads related_case_ids from provisions
  - [x] 4.2 Link judicial_decisions.json entries to statutory provisions
  - [x] 4.3 Integrate LawCaseMatcher into NLPService (law_student and professional_lawyer roles only)
  - [x] 4.4 Add cases array to chat query API response

- [x] 5. Implement Baseline Evaluator
  - [x] 5.1 Create BaselineEvaluator service that runs TF-IDF vs semantic on evaluation_set.json
  - [x] 5.2 Report MRR, Recall@5, avg latency, no-match rate for both methods
  - [x] 5.3 Add GET /api/admin/evaluate/baseline endpoint
  - [x] 5.4 Add evaluation results display to Admin dashboard

- [x] 6. Implement Document Analyzer
  - [x] 6.1 Create DocumentAnalyzer service (PDF/TXT extraction, classification, clause matching)
  - [x] 6.2 Add POST /api/analyze/document endpoint (role-gated: law_student, professional_lawyer)
  - [x] 6.3 Create DocumentAnalyzer.jsx frontend component with file upload UI
  - [x] 6.4 Add document upload button to Chat.jsx input bar (role-gated)

- [x] 7. Enhance NLPService and Role Adapter
  - [x] 7.1 Update NLPService to use DatasetLoader (multi-domain) instead of single file
  - [x] 7.2 Add domain detection to build_response (tag each response with its legal domain)
  - [x] 7.3 Add legal disclaimer to every response
  - [x] 7.4 Expand SuggestedQuestions.jsx question pools to cover all 6 domains per role
  - [x] 7.5 Update HELP_RESPONSE to list all 6 law domains

- [x] 8. Database Migration and Model Updates
  - [x] 8.1 Create migration 0004 adding domain and retrieval_source to query_logs
  - [x] 8.2 Add legal_domain to escalation_requests table
  - [x] 8.3 Update QueryLog model and to_dict to include domain and retrieval_source
  - [x] 8.4 Update EscalationRequest model to include legal_domain

- [x] 9. Admin Dashboard Enhancements
  - [x] 9.1 Add GET /api/admin/metrics/domains endpoint (query volume + ratings by domain)
  - [x] 9.2 Add PUT /api/admin/config/retrieval-mode endpoint
  - [x] 9.3 Add GET /api/admin/escalations and PUT /api/admin/escalations/<id> endpoints
  - [x] 9.4 Add Domains tab to Admin.jsx with domain breakdown chart
  - [x] 9.5 Add Escalations tab to Admin.jsx with status management
  - [x] 9.6 Add retrieval mode toggle to Admin.jsx settings

- [x] 10. Frontend Chat UI Improvements
  - [x] 10.1 Add DomainBadge.jsx component
  - [x] 10.2 Add CaseCard.jsx component for judicial decisions
  - [x] 10.3 Update Chat.jsx to display domain badge and disclaimer per response
  - [x] 10.4 Update Chat.jsx to render CaseCard components when cases are returned
  - [x] 10.5 Update escalate endpoint call to pass legal_domain from last response
