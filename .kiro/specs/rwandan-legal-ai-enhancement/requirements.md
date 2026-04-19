# Requirements Document

## Introduction

This document specifies the requirements for enhancing the existing Rwanda Legal Chatbot (LCS) — an AI-powered legal information system built as part of an academic research study titled *"AI-Powered Legal Support and Analysis System for Rwanda"*.

### Academic Context

The study investigates whether an automated ML-based legal support system can meaningfully improve upon the limitations of manual legal information access in Rwanda. The current system covers GBV and family law using TF-IDF search over a single JSON dataset. This enhancement expands the system to cover all major Rwandan law domains, improves the NLP/ML pipeline with semantic search and law-case matching, adds legal document analysis, strengthens citation and source referencing, and refines the user experience for three distinct roles: citizen, law student, and professional lawyer.

The system is an **informational support tool only** and is not a substitute for qualified lawyers or judges. It is limited to digitally available Rwandan legal data sourced from the Official Gazette and requires internet and device access to operate.

### Research Hypotheses Addressed

The following research hypotheses (H1–H5) are traceable to specific requirements in this document:

| Hypothesis | Statement | Addressed By |
|---|---|---|
| **H1** | The current manual/TF-IDF system has significant limitations in efficiency, accuracy, and accessibility compared to an automated ML-based system | Req 0 (Baseline), Req 2, Req 4 |
| **H2** | Clean, relevant, well-structured datasets significantly improve ML model performance | Req 1 (data quality metrics) |
| **H3** | Selecting an algorithm matching dataset characteristics leads to higher accuracy | Req 2, Req 4 (comparative benchmarking) |
| **H4** | Properly trained ML models produce significantly more accurate results than untrained baselines | Req 4 (before/after accuracy comparison) |
| **H5** | A user-friendly interface significantly improves usability and adoption | Req 7 (usability metrics) |

### Research Questions Addressed

| Research Question | Addressed By |
|---|---|
| RQ1: What challenges exist in the current manual system? | Req 0 (Baseline Comparison) |
| RQ2: What data types and sources are needed? | Req 1 (Dataset Acquisition) |
| RQ3: Which ML algorithm is most suitable? | Req 2, Req 4 (Algorithm Selection & Benchmarking) |
| RQ4: How does training affect accuracy? | Req 4 (Model Evaluation) |
| RQ5: How does the UI influence user adoption? | Req 7 (Usability & UX) |

### Target Users

- **Citizens**: General public with no legal background, seeking plain-language legal information.
- **Law Students**: Academic users requiring statutory depth, article references, and related provisions.
- **Legal Professionals**: Practising advocates requiring full statutory text, complete citations, and cross-references.

### Scope and Limitations

- Legal domains: All major Rwandan laws published in the Official Gazette.
- The system covers only digitally available data; laws not yet digitised are out of scope.
- The system requires internet and device access.
- AI accuracy is inherently limited; responses must always carry a disclaimer that they are not certified legal advice.

The enhancements directly address the five academic objectives: analysing access challenges, acquiring and preparing broader legal datasets, selecting appropriate ML/NLP algorithms, training and fine-tuning models on Rwandan legal texts, and delivering a user-friendly intelligent legal chatbot.

---

## Glossary

- **System**: The Rwanda Legal Chatbot (LCS) backend and frontend as a whole.
- **NLP_Service**: The Python service (`nlp_service.py`) responsible for query processing, retrieval, and response generation.
- **Legal_Dataset**: The structured collection of Rwandan legal texts, regulations, and judicial decisions used by the NLP_Service.
- **Retrieval_Engine**: The component within NLP_Service that finds relevant legal provisions for a given query.
- **Semantic_Search**: A retrieval method that uses dense vector embeddings to match queries by meaning rather than keyword overlap.
- **TF-IDF_Baseline**: The existing TF-IDF retrieval method, retained as a comparative baseline for evaluating ML improvements (relevant to H1, H3).
- **Law_Case_Matcher**: The component that links a user query to both statutory provisions and relevant judicial decisions.
- **Document_Analyzer**: The component that accepts an uploaded legal document and extracts, classifies, and summarises its legal content.
- **Citation_Engine**: The component that formats and attaches source references (law, article, date) to every response.
- **Role_Adapter**: The component that tailors response depth, tone, and structure to the active session role (citizen, law_student, professional_lawyer).
- **Admin_Dashboard**: The existing administrative interface used to monitor usage, manage users, and review conversation logs.
- **Citizen**: A registered or guest user with no legal background seeking plain-language legal information.
- **Law_Student**: A registered user studying law who requires academic-depth explanations with statutory references.
- **Professional_Lawyer**: A registered user who is a practising advocate requiring full statutory text, citations, and cross-references.
- **Guest**: An unauthenticated user subject to the query limit.
- **Escalation**: The process by which a user is referred to a human legal professional.
- **Official_Gazette**: Rwanda's official publication of laws and regulations, the authoritative source for Rwandan legislation.
- **Embedding_Model**: A machine learning model that converts text into dense numerical vectors for semantic similarity computation.
- **Fine_Tuning**: The process of further training a pre-trained model on domain-specific data to improve accuracy on that domain.
- **Round_Trip**: The property that parsing a document and then printing it back produces an equivalent representation.
- **MRR**: Mean Reciprocal Rank — a retrieval quality metric measuring how highly the first correct result is ranked.
- **Recall@5**: The proportion of queries for which the correct answer appears in the top-5 retrieved results.
- **SUS**: System Usability Scale — a standardised 10-item questionnaire producing a usability score from 0 to 100.
- **Baseline_Evaluator**: The component that runs the TF-IDF_Baseline and the enhanced Retrieval_Engine against the same evaluation set to produce a comparative performance report.

---

## Requirements

### Requirement 0: Baseline Comparison and Access Challenge Analysis

> **Hypothesis traceability:** H1 — *"The current system has significant limitations in efficiency, accuracy, and accessibility compared to an automated ML-based system."*
> **Research question:** RQ1 — *"What challenges exist in the current manual system?"*

**User Story:** As a researcher, I want the system to document and measure the limitations of the existing TF-IDF-based retrieval approach, so that the improvement delivered by the enhanced ML pipeline can be quantified and reported.

#### Acceptance Criteria

1. THE System SHALL include a Baseline_Evaluator that runs both the TF-IDF_Baseline and the enhanced Retrieval_Engine against the same evaluation set of at minimum 50 labelled query-answer pairs.
2. WHEN the Baseline_Evaluator is executed, THE Baseline_Evaluator SHALL report the following metrics for both the TF-IDF_Baseline and the enhanced Retrieval_Engine: MRR, Recall@5, average response latency in milliseconds, and the percentage of queries returning zero results (no-match rate).
3. THE Baseline_Evaluator SHALL output a structured JSON comparison report containing side-by-side metric values for both retrieval methods and a computed improvement delta for each metric.
4. WHEN the enhanced Retrieval_Engine is deployed, THE System SHALL record the date of deployment and the baseline metrics at that date in a versioned evaluation log, so that longitudinal improvement can be tracked.
5. THE Baseline_Evaluator SHALL document the following known limitations of the TF-IDF_Baseline: vocabulary mismatch (keyword dependency), single-domain coverage (GBV and family law only), no multi-turn context, and no role-tailored responses.
6. IF the enhanced Retrieval_Engine does not achieve a statistically measurable improvement over the TF-IDF_Baseline on MRR or Recall@5, THEN THE Baseline_Evaluator SHALL flag this in the comparison report with a recommendation to review the Embedding_Model selection.

---

### Requirement 1: Expanded Multi-Domain Legal Dataset

> **Hypothesis traceability:** H2 — *"Clean, relevant, well-structured datasets significantly improve ML model performance."*
> **Research question:** RQ2 — *"What data types and sources are needed?"*

**User Story:** As a citizen, law student, or professional lawyer, I want to ask questions about any major area of Rwandan law — not just GBV and family law — so that I can get accurate legal information across criminal, civil, land, commercial, and constitutional topics.

#### Acceptance Criteria

1. THE Legal_Dataset SHALL contain structured entries covering at minimum the following Rwandan law domains: GBV and family law (existing), criminal law (Penal Code), civil law (civil liability and contracts), land law (Land Law No. 43/2013 and related regulations), commercial law (Company Law, investment regulations), and constitutional law (Constitution of Rwanda 2003 as revised).
2. WHEN a new legal domain entry is added to the Legal_Dataset, THE Legal_Dataset SHALL include the fields: `id`, `source_law`, `law_number`, `publication_date`, `domain`, `intent`, `user_question`, `simplified_answer`, `legal_answer`, `article_reference`, `category`, `offense_type`, `penalty_imprisonment`, `penalty_fine_rwf`, `severity`, and `user_type`.
3. THE Legal_Dataset SHALL contain a minimum of 300 entries across all domains upon initial release of this enhancement.
4. WHEN a legal provision in the Official_Gazette is amended, THE Legal_Dataset SHALL include a `superseded_by` field referencing the replacing entry so that the NLP_Service can return only current law.
5. THE Legal_Dataset SHALL include at minimum 20 judicial decision summaries linked to statutory provisions via a `related_case_ids` field, to support law-case matching.
6. THE Legal_Dataset SHALL be stored in a format that supports both the existing JSON loading path and future database-backed storage without requiring changes to the NLP_Service interface.
7. WHEN the Legal_Dataset is loaded by the NLP_Service, THE NLP_Service SHALL validate that each entry contains the required fields and log a warning for any entry that is missing a required field, without halting startup.
8. THE Legal_Dataset SHALL achieve a data quality score of at minimum 95% field completeness across all required fields, measured as the percentage of entries where no required field is null or empty, to support H2.
9. WHEN a dataset quality audit is run, THE System SHALL report the percentage of entries with: (a) both `simplified_answer` and `legal_answer` populated, (b) a valid `article_reference` traceable to the Official_Gazette, and (c) a `user_type` value drawn from the defined set (`citizen`, `law_student`, `legal_professional`, `all`).
10. THE Legal_Dataset SHALL source all entries exclusively from the Official Gazette of Rwanda or officially published court decisions, and each entry SHALL include a `source_url` or `gazette_reference` field to enable independent verification.

---

### Requirement 2: Improved Retrieval Pipeline with Semantic Search

> **Hypothesis traceability:** H3 — *"Selecting an algorithm matching dataset characteristics leads to higher accuracy."*
> **Research question:** RQ3 — *"Which ML algorithm is most suitable?"*

**User Story:** As a user, I want the chatbot to understand the meaning of my question — not just match keywords — so that I get relevant answers even when I don't use exact legal terminology.

#### Acceptance Criteria

1. THE Retrieval_Engine SHALL support two retrieval modes: TF-IDF (existing, retained as comparative baseline per Req 0) and Semantic_Search using dense vector embeddings.
2. WHEN a query is submitted, THE Retrieval_Engine SHALL use Semantic_Search as the primary retrieval method and fall back to TF-IDF if the Embedding_Model is unavailable.
3. WHEN Semantic_Search is active, THE Retrieval_Engine SHALL compute cosine similarity between the query embedding and pre-computed Legal_Dataset embeddings and return the top-5 results with similarity scores above 0.30.
4. THE NLP_Service SHALL pre-compute and cache Legal_Dataset embeddings at startup so that query-time latency does not include embedding computation for the dataset.
5. WHEN the Legal_Dataset is updated, THE NLP_Service SHALL recompute and persist the embedding cache within 60 seconds of the update being applied.
6. THE Retrieval_Engine SHALL expose a configuration parameter `retrieval_mode` that accepts values `semantic`, `tfidf`, or `hybrid`, allowing the Admin_Dashboard to switch modes without redeployment.
7. WHERE `retrieval_mode` is set to `hybrid`, THE Retrieval_Engine SHALL combine TF-IDF and Semantic_Search scores using a weighted sum (default weights: 0.4 TF-IDF, 0.6 semantic) and return the top-5 results.
8. WHEN a query returns zero results above the relevance threshold in both retrieval modes, THE NLP_Service SHALL return a structured no-match response indicating the query domain and suggesting rephrasing, rather than a generic error.
9. FOR ALL valid query strings, the Retrieval_Engine's ranked result list SHALL be deterministic given the same Legal_Dataset and embedding cache (idempotence of retrieval).
10. THE Retrieval_Engine's algorithm selection SHALL be justified by a comparative evaluation report (produced by the Baseline_Evaluator per Req 0) showing that the selected algorithm achieves higher MRR and Recall@5 than the TF-IDF_Baseline on the Rwandan legal evaluation set, in support of H3.

---

### Requirement 3: Law-Case Matching

**User Story:** As a law student or professional lawyer, I want the chatbot to link statutory provisions to relevant judicial decisions, so that I can understand how the law has been applied in practice.

#### Acceptance Criteria

1. THE Law_Case_Matcher SHALL, for each retrieved statutory provision, check the Legal_Dataset for linked judicial decision summaries via the `related_case_ids` field and include them in the response when the session role is `law_student` or `professional_lawyer`.
2. WHEN a judicial decision is included in a response, THE Law_Case_Matcher SHALL include the case name, court, year, and a one-sentence holding summary.
3. WHEN the session role is `citizen`, THE Law_Case_Matcher SHALL omit judicial decision details from the response to avoid information overload.
4. THE Law_Case_Matcher SHALL rank linked cases by relevance score (inherited from the parent provision's retrieval score) and include a maximum of 3 cases per response.
5. IF no linked judicial decisions exist for a retrieved provision, THEN THE Law_Case_Matcher SHALL omit the cases section entirely rather than displaying an empty section.

---

### Requirement 4: Model Fine-Tuning and Evaluation on Rwandan Legal Texts

> **Hypothesis traceability:** H3 — *"Selecting an algorithm matching dataset characteristics leads to higher accuracy."* H4 — *"Properly trained ML models produce significantly more accurate results."*
> **Research question:** RQ3 — *"Which ML algorithm is most suitable?"* RQ4 — *"How does training affect accuracy?"*

**User Story:** As a system administrator, I want the NLP models to be trained on Rwandan legal vocabulary and context, so that domain-specific terms and legal concepts are handled accurately.

#### Acceptance Criteria

1. THE NLP_Service SHALL use an Embedding_Model that has been fine-tuned or selected based on performance on a Rwandan legal text evaluation set of at minimum 50 query-answer pairs.
2. WHEN evaluating candidate Embedding_Models, THE NLP_Service's evaluation script SHALL report Mean Reciprocal Rank (MRR) and Recall@5 on the evaluation set, and the selected model SHALL achieve MRR ≥ 0.60 and Recall@5 ≥ 0.75.
3. THE NLP_Service SHALL support swapping the Embedding_Model via a configuration parameter `embedding_model_name` without requiring code changes.
4. WHEN the OpenAI fallback is active, THE NLP_Service SHALL pass the retrieved Legal_Dataset context to the language model as a system prompt so that responses are grounded in Rwandan law rather than general legal knowledge.
5. THE NLP_Service SHALL include a model evaluation script that can be run independently to benchmark retrieval quality against the evaluation set and output a JSON report.
6. THE model evaluation script SHALL produce a before/after accuracy comparison report showing MRR and Recall@5 for: (a) the TF-IDF_Baseline (pre-training baseline), (b) a generic pre-trained Embedding_Model without domain fine-tuning, and (c) the domain-adapted Embedding_Model, to provide evidence for H4.
7. WHEN the domain-adapted Embedding_Model does not outperform the generic pre-trained model by at least 5 percentage points on MRR, THE evaluation script SHALL include a recommendation to collect additional domain-specific training data or adjust fine-tuning hyperparameters.
8. THE evaluation script SHALL record the training dataset size, number of fine-tuning epochs, and final evaluation metrics in a versioned model card file, so that the research study can reproduce and cite the training conditions.

---

### Requirement 5: Legal Document Analysis

**User Story:** As a law student or professional lawyer, I want to upload a legal document (contract, court ruling, or statute excerpt) and receive an analysis of its key provisions, legal classification, and relevant Rwandan law references, so that I can quickly understand its legal implications.

#### Acceptance Criteria

1. THE Document_Analyzer SHALL accept uploaded files in PDF and plain-text (.txt) formats with a maximum size of 5 MB.
2. WHEN a file is uploaded, THE Document_Analyzer SHALL extract the text content, classify the document type (contract, court ruling, statute, petition, or unknown), and return the classification with a confidence score.
3. WHEN a document is classified, THE Document_Analyzer SHALL identify and extract key legal clauses or provisions from the document text.
4. WHEN key clauses are extracted, THE Document_Analyzer SHALL query the Retrieval_Engine with each clause to find matching Rwandan legal provisions and return the top-3 matches per clause.
5. THE Document_Analyzer SHALL produce a structured summary containing: document type, extracted clauses (maximum 10), matched Rwandan law provisions with citations, and a plain-language summary for citizen-role users.
6. IF a document contains text in Kinyarwanda, THEN THE Document_Analyzer SHALL process the Kinyarwanda text without returning an error, and SHALL include a note in the response indicating that Kinyarwanda processing accuracy may be lower than English.
7. WHEN a document upload fails due to unsupported format or size, THE Document_Analyzer SHALL return a descriptive error message specifying the constraint violated.
8. THE Document_Analyzer SHALL not store the uploaded document content beyond the duration of the analysis request; only the structured analysis result SHALL be persisted to the QueryLog.

---

### Requirement 6: Citation and Source Referencing

**User Story:** As any user, I want every legal answer to include clear, accurate citations to the specific Rwandan law and article it is based on, so that I can verify the information independently.

#### Acceptance Criteria

1. THE Citation_Engine SHALL attach at least one citation to every response that is sourced from the Legal_Dataset, including the law name, law number, article number, and publication date.
2. WHEN a response is generated from multiple retrieved provisions, THE Citation_Engine SHALL include a citation for each provision used, up to a maximum of 5 citations per response.
3. THE Citation_Engine SHALL format citations consistently as: `[Law Name] [Law Number], Article [N] ([Publication Year])` — for example, `Law on Prevention and Punishment of Gender-Based Violence 59/2008, Article 16 (2008)`.
4. WHEN the OpenAI fallback generates a response, THE Citation_Engine SHALL still attach citations derived from the retrieved Legal_Dataset context, not from the language model's output.
5. THE Citation_Engine SHALL include a `verified` boolean field in each citation object indicating whether the article reference has been cross-checked against the Official_Gazette entry in the Legal_Dataset.
6. FOR ALL responses sourced from the Legal_Dataset, parsing the citation list and re-formatting it SHALL produce an equivalent citation list (round-trip property of the citation formatter).
7. WHEN a response is of type `intent` (greeting, thanks, help) or `scope_filter`, THE Citation_Engine SHALL return an empty citations array rather than null.

---

### Requirement 7: Role-Tailored User Experience and Usability

> **Hypothesis traceability:** H5 — *"A user-friendly interface significantly improves usability and adoption."*
> **Research question:** RQ5 — *"How does the UI influence user adoption?"*

**User Story:** As a user with a specific role (citizen, law student, or professional lawyer), I want the chatbot interface and responses to be adapted to my level of legal knowledge and needs, so that the information is immediately useful to me without requiring translation or filtering.

#### Acceptance Criteria

1. THE Role_Adapter SHALL produce structurally distinct responses for each of the three roles: citizen responses SHALL use plain language with no legal jargon; law_student responses SHALL include an overview, legal provision, statutory reference, and related provisions; professional_lawyer responses SHALL include full statutory text, complete citation, offense classification, penalty details, and cross-references.
2. WHEN a citizen-role user receives a response, THE Role_Adapter SHALL include a plain-language explanation of any penalty in human terms (e.g., "up to 5 years in prison") rather than statutory language.
3. WHEN a professional_lawyer-role user receives a response, THE Role_Adapter SHALL include all available fields from the matched Legal_Dataset entry without truncation.
4. THE System SHALL display the active session role as a visible label in the chat interface at all times during a session.
5. WHEN a user selects a role at session start, THE System SHALL persist that role for the entire session and use it for all subsequent queries in that session.
6. THE System SHALL provide role-specific suggested questions in the autocomplete dropdown, drawn from a question pool relevant to each role's typical use cases.
7. WHEN the Legal_Dataset is expanded to new domains, THE Role_Adapter SHALL apply the same role-tailoring logic to new domain entries without requiring code changes, provided the new entries follow the standard schema.
8. THE System SHALL display a legal disclaimer on every chatbot response informing the user that the information is not certified legal advice and is not a substitute for a qualified lawyer or judge.
9. THE System SHALL achieve a System Usability Scale (SUS) score of at minimum 70 (classified as "Good") when evaluated with a representative sample of at minimum 10 users drawn from the three target user groups (citizen, law student, legal professional), to provide evidence for H5.
10. WHEN a usability evaluation is conducted, THE System SHALL record the SUS scores per user group and the overall mean SUS score in a usability report, enabling comparison between the pre-enhancement and post-enhancement versions of the interface.
11. THE System SHALL complete the rendering of a chatbot response within 3 seconds of the query being submitted under normal network conditions, as perceived response latency directly affects usability and adoption (H5).
12. THE System SHALL be accessible on both desktop and mobile browsers without requiring a native application installation, to maximise adoption among citizens who primarily access the internet via mobile devices.

---

### Requirement 8: Enhanced Escalation and Lawyer Referral

**User Story:** As a citizen who cannot resolve their legal issue through the chatbot, I want to be connected to a qualified Rwandan lawyer or legal aid organisation, so that I can get professional help.

#### Acceptance Criteria

1. WHEN a user submits an escalation request, THE System SHALL record the session ID, user ID (if authenticated), legal topic, and the domain of the last retrieved provision in the EscalationRequest record.
2. THE System SHALL present escalation contact information categorised by legal domain (e.g., GBV contacts, land law contacts, commercial law contacts) rather than a single generic list.
3. WHEN an escalation request is created, THE System SHALL set its status to `pending` and expose it in the Admin_Dashboard for follow-up.
4. THE Admin_Dashboard SHALL allow an administrator to update an escalation request status to `referred` or `closed` and record a timestamp for each status change.
5. WHEN a user has submitted an escalation request in the current session, THE System SHALL disable the escalation button for that session to prevent duplicate requests.
6. IF a user's query matches a domain for which no Legal_Dataset entries exist, THEN THE System SHALL proactively suggest escalation after the no-match response.

---

### Requirement 9: Admin Dashboard Enhancements

**User Story:** As an administrator, I want to monitor the quality and coverage of the legal knowledge base and track user satisfaction across all law domains, so that I can identify gaps and prioritise dataset improvements.

#### Acceptance Criteria

1. THE Admin_Dashboard SHALL display a breakdown of query volume by legal domain, updated in near-real-time (within 60 seconds of a query being logged).
2. THE Admin_Dashboard SHALL display the average response rating (thumbs up/down ratio) per legal domain over configurable time periods (last 7 days, 30 days, all time).
3. THE Admin_Dashboard SHALL display the no-match rate (percentage of queries returning zero results) per domain, to identify knowledge gaps.
4. WHEN the no-match rate for any domain exceeds 20% over a 7-day period, THE Admin_Dashboard SHALL highlight that domain with a visual indicator.
5. THE Admin_Dashboard SHALL provide an interface for administrators to add, edit, or deactivate Legal_Dataset entries without requiring a system restart.
6. WHEN a Legal_Dataset entry is edited or deactivated via the Admin_Dashboard, THE System SHALL log the change in the existing audit log with the administrator's user ID, timestamp, and the before/after values of changed fields.
7. THE Admin_Dashboard SHALL display the current retrieval mode (`semantic`, `tfidf`, or `hybrid`) and allow an administrator to change it, with the change taking effect within 5 seconds without restarting the service.

---

### Requirement 10: Dataset Parser and Serializer

**User Story:** As a developer or administrator, I want to import and export the Legal_Dataset in a well-defined format, so that dataset updates can be applied reliably and the data can be audited or migrated.

#### Acceptance Criteria

1. THE System SHALL include a Dataset_Parser that reads Legal_Dataset files in JSON format and validates each entry against the required schema defined in Requirement 1.
2. WHEN a Legal_Dataset file contains an entry that fails schema validation, THE Dataset_Parser SHALL collect all validation errors and return them in a structured error report rather than halting on the first error.
3. THE System SHALL include a Dataset_Printer that serializes the in-memory Legal_Dataset back to a valid JSON file.
4. FOR ALL valid Legal_Dataset files, parsing the file with Dataset_Parser and then printing with Dataset_Printer and then parsing again SHALL produce an equivalent dataset (round-trip property).
5. WHEN the Dataset_Parser encounters a `superseded_by` reference that points to a non-existent entry ID, THE Dataset_Parser SHALL include a referential integrity warning in the validation report.
6. THE Dataset_Parser SHALL accept Legal_Dataset files encoded in UTF-8 to support Kinyarwanda characters in legal text fields.
