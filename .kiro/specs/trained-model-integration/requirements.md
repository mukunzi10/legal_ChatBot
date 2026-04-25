# Requirements Document

## Introduction

This document specifies the requirements for integrating the fine-tuned sentence-transformer model into the Rwanda Legal Chatbot (LCS) and rebuilding the system to demonstrably satisfy the five academic research objectives of the study *"AI-Powered Legal Support and Analysis System for Rwanda"*.

### Background

The current system uses the pre-trained `sentence-transformers/all-MiniLM-L6-v2` model without any domain fine-tuning (`fine_tuning.applied = false` in `model_card.json`). A training pipeline exists (`train_model.py`, `Rwanda_Legal_AI_Training_Colab.ipynb`) that fine-tunes the model on 99 Rwandan legal provisions using `MultipleNegativesRankingLoss` and produces evaluation metrics (accuracy, precision, recall, F1). This feature integrates the trained model output into the live retrieval pipeline, updates all dependent components, and rebuilds the chat UI and admin dashboard to surface the improvement evidence required by the research study.

### Five Research Objectives Addressed

| Objective | Statement | Addressed By |
|---|---|---|
| **O1** | Analyse current challenges in accessing and applying Rwandan legal information using manual methods | Req 1 (Challenge Analysis) |
| **O2** | Acquire and prepare relevant legal datasets (laws, regulations, judicial decisions) | Req 2 (Dataset Readiness) |
| **O3** | Select appropriate ML and NLP algorithms for legal text analysis and law-case matching | Req 3 (Algorithm Selection Evidence) |
| **O4** | Train and fine-tune models using Rwandan legal texts to improve accuracy and relevance | Req 4 (Fine-Tuned Model Integration) |
| **O5** | Design and implement a user-friendly intelligent legal chatbot system | Req 5 (Chat UI Rebuild), Req 6 (Admin Dashboard) |

### Scope

- Backend: Flask + SQLAlchemy + JWT auth (`backend/`)
- Frontend: React (`frontend/src/`)
- Training artefacts: `backend/app/models/trained/` (produced by `train_model.py`)
- Existing retrieval: `retrieval_engine.py` (semantic / TF-IDF / hybrid)
- Existing NLP pipeline: `nlp_service.py`
- Existing evaluation: `baseline_evaluator.py`
- Model card: `backend/app/data/model_card.json`

---

## Glossary

- **System**: The Rwanda Legal Chatbot (LCS) backend and frontend as a whole.
- **Trained_Model**: The fine-tuned sentence-transformer model produced by `train_model.py` or the Colab notebook, stored in `backend/app/models/trained/`.
- **Pre_Trained_Model**: The generic `sentence-transformers/all-MiniLM-L6-v2` model without domain fine-tuning.
- **Retrieval_Engine**: The component in `retrieval_engine.py` that finds relevant legal provisions for a given query.
- **NLP_Service**: The Python service in `nlp_service.py` responsible for query processing, retrieval, and response generation.
- **Model_Card**: The JSON file at `backend/app/data/model_card.json` that records model metadata, training conditions, and evaluation metrics.
- **Training_Metrics**: The set of evaluation values produced by `train_model.py`: accuracy, precision, recall, and F1-score on the 20% held-out test set.
- **Embedding_Cache**: The pre-computed dense vector representations of the Legal_Dataset stored in `backend/app/data/embeddings_cache.pkl`.
- **Baseline_Evaluator**: The component in `baseline_evaluator.py` that compares TF-IDF and semantic retrieval on a labelled evaluation set.
- **Admin_Dashboard**: The React page at `frontend/src/pages/Admin.jsx` used by administrators to monitor the system.
- **Chat_UI**: The React page at `frontend/src/pages/Chat.jsx` that provides the conversational interface.
- **Legal_Dataset**: The structured collection of 99 Rwandan legal provisions across 6 domains loaded by `dataset_loader.py`.
- **Session_Role**: The user role selected at session start: `citizen`, `law_student`, or `professional_lawyer`.
- **MRR**: Mean Reciprocal Rank — a retrieval quality metric.
- **Recall@5**: The proportion of queries for which the correct answer appears in the top-5 retrieved results.
- **SUS**: System Usability Scale — a standardised usability score from 0 to 100.
- **Fine_Tuning**: The process of further training a pre-trained model on domain-specific data using contrastive learning.
- **Training_Config**: The JSON file at `backend/app/models/trained/training_config.json` recording training hyperparameters.
- **Evaluation_Results**: The JSON file at `backend/app/models/trained/evaluation_results.json` recording per-class and overall metrics.

---

## Requirements

### Requirement 1: Manual Access Challenge Analysis (Objective 1)

> **Objective traceability:** O1 — *"Analyse current challenges in accessing and applying Rwandan legal information using manual methods."*

**User Story:** As a researcher, I want the system to document and expose the measurable limitations of the pre-fine-tuning, TF-IDF-based retrieval approach, so that the improvement delivered by the fine-tuned model can be quantified and cited in the research study.

#### Acceptance Criteria

1. THE Baseline_Evaluator SHALL run both the TF-IDF retrieval mode and the semantic retrieval mode (using the Pre_Trained_Model) against the same evaluation set of at minimum 50 labelled query-answer pairs and record MRR, Recall@5, average latency in milliseconds, and no-match rate for each mode.
2. WHEN the Baseline_Evaluator produces its comparison report, THE Baseline_Evaluator SHALL include a `manual_access_challenges` section documenting the following limitations of the TF-IDF approach: vocabulary mismatch (keyword dependency), single-domain coverage, absence of multi-turn context, and absence of role-tailored responses.
3. THE Baseline_Evaluator SHALL persist the comparison report as a versioned JSON file in `backend/app/data/evaluation_logs/` with a timestamp in the filename, so that longitudinal improvement can be tracked across training iterations.
4. WHEN the Baseline_Evaluator is triggered via the Admin_Dashboard, THE Admin_Dashboard SHALL display the challenge analysis results alongside the metric comparison, so that the evidence for O1 is visible without inspecting raw files.
5. IF the semantic retrieval mode using the Pre_Trained_Model does not achieve a measurable improvement over TF-IDF on MRR or Recall@5, THEN THE Baseline_Evaluator SHALL include a `recommendation` field in the report advising review of the Embedding_Model or dataset quality.
6. THE Baseline_Evaluator SHALL record the evaluation date, dataset size, and retrieval mode in every versioned report so that the research study can reproduce and cite the evaluation conditions.

---

### Requirement 2: Dataset Readiness Verification (Objective 2)

> **Objective traceability:** O2 — *"Acquire and prepare relevant legal datasets (laws, regulations, judicial decisions)."*

**User Story:** As a system administrator, I want the system to verify and report on the completeness and quality of the Legal_Dataset before and after training, so that the dataset preparation work required by Objective 2 is demonstrably complete.

#### Acceptance Criteria

1. THE NLP_Service SHALL, at startup, run a dataset quality audit and log a structured report containing: total entry count, count per domain, percentage of entries with both `simplified_answer` and `legal_answer` populated, percentage with a valid `article_reference`, and overall field completeness score.
2. WHEN the dataset quality audit is run, THE NLP_Service SHALL log a warning for each entry missing a required field (`id`, `domain`, `intent`, `user_question`, `simplified_answer`, `legal_answer`, `article_reference`) without halting startup.
3. THE Admin_Dashboard SHALL expose a "Dataset Quality" panel displaying the audit report produced at startup, including entry counts per domain and the overall completeness score.
4. THE Legal_Dataset SHALL include at minimum 6 domains: GBV and family law, criminal law, civil law, land law, commercial law, and constitutional law, with at minimum 5 entries per domain.
5. THE Legal_Dataset SHALL include at minimum 8 judicial decision summaries in `judicial_decisions.json`, each linked to at least one statutory provision via a `related_provisions` field, to support law-case matching.
6. WHEN a new entry is added to the Legal_Dataset, THE NLP_Service SHALL recompute the Embedding_Cache within 60 seconds of the dataset file being updated, so that the new entry is immediately searchable.
7. FOR ALL valid Legal_Dataset JSON files, parsing the file and serialising it back to JSON SHALL produce an equivalent file (round-trip property), ensuring the dataset loader does not silently drop or transform fields.
8. THE Legal_Dataset SHALL be stored in UTF-8 encoding to support Kinyarwanda characters in legal text fields.

---

### Requirement 3: Algorithm Selection Evidence (Objective 3)

> **Objective traceability:** O3 — *"Select appropriate ML and NLP algorithms for legal text analysis and law-case matching."*

**User Story:** As a researcher, I want the system to produce a comparative evaluation report showing why the sentence-transformer semantic search algorithm was selected over TF-IDF for Rwandan legal text retrieval, so that the algorithm selection decision is evidence-based and citable.

#### Acceptance Criteria

1. THE Retrieval_Engine SHALL support three retrieval modes: `tfidf`, `semantic`, and `hybrid`, selectable via the `retrieval_mode` configuration parameter without redeployment.
2. WHEN the Baseline_Evaluator runs a full comparison, THE Baseline_Evaluator SHALL evaluate all three modes (`tfidf`, `semantic`, `hybrid`) on the same labelled evaluation set and include all three sets of metrics in the comparison report.
3. THE comparison report SHALL include a `selected_algorithm` field identifying the mode with the highest MRR on the evaluation set, and a `selection_rationale` field explaining why that mode was chosen.
4. WHEN `retrieval_mode` is `hybrid`, THE Retrieval_Engine SHALL combine TF-IDF and semantic scores using a weighted sum with default weights 0.4 (TF-IDF) and 0.6 (semantic), and return the top-5 results above a similarity threshold of 0.25.
5. WHEN `retrieval_mode` is `semantic`, THE Retrieval_Engine SHALL use the Trained_Model (if available at `backend/app/models/trained/`) in preference to the Pre_Trained_Model, falling back to the Pre_Trained_Model if the Trained_Model directory is absent or invalid.
6. THE Admin_Dashboard SHALL display the currently active retrieval mode and allow an administrator to switch between `tfidf`, `semantic`, and `hybrid` modes, with the change taking effect within 5 seconds without restarting the service.
7. THE Retrieval_Engine SHALL produce deterministic ranked results for the same query, dataset, and embedding cache (idempotence of retrieval), so that evaluation results are reproducible.
8. THE Law_Case_Matcher SHALL use the same retrieval score from the Retrieval_Engine to rank linked judicial decisions, returning a maximum of 3 cases per response ordered by descending relevance score.

---

### Requirement 4: Fine-Tuned Model Integration (Objective 4)

> **Objective traceability:** O4 — *"Train and fine-tune models using Rwandan legal texts to improve accuracy and relevance."*

**User Story:** As a system administrator, I want the chatbot to use the fine-tuned sentence-transformer model trained on Rwandan legal texts, so that retrieval accuracy is improved over the generic pre-trained model and the training investment is reflected in live responses.

#### Acceptance Criteria

1. WHEN the Retrieval_Engine initialises in `semantic` or `hybrid` mode, THE Retrieval_Engine SHALL load the Trained_Model from `backend/app/models/trained/` if that directory exists and contains a valid sentence-transformer model, and SHALL log which model path was loaded.
2. IF the `backend/app/models/trained/` directory is absent or does not contain a valid model, THEN THE Retrieval_Engine SHALL fall back to loading the Pre_Trained_Model (`all-MiniLM-L6-v2`) and log a warning indicating that the fine-tuned model was not found.
3. WHEN the Trained_Model is loaded, THE NLP_Service SHALL recompute the Embedding_Cache using the Trained_Model's encoder and persist the updated cache to `backend/app/data/embeddings_cache.pkl`, invalidating any cache computed with the Pre_Trained_Model.
4. THE Model_Card SHALL be updated to reflect `fine_tuning.applied = true` when the Trained_Model is loaded, and SHALL include the training date, dataset size, number of epochs, loss function, and the Training_Metrics (accuracy, precision, recall, F1-score) from `backend/app/models/trained/evaluation_results.json`.
5. WHEN the Admin_Dashboard loads the "Model" tab, THE Admin_Dashboard SHALL display the current Model_Card contents including: model name, fine-tuning status, training date, dataset size, and Training_Metrics (accuracy, precision, recall, F1-score).
6. THE NLP_Service SHALL expose a `/api/admin/model/status` endpoint that returns the current model name, fine-tuning status, training date, and Training_Metrics as a JSON object, so that the Admin_Dashboard can display live model information.
7. WHEN the Trained_Model is active, THE Retrieval_Engine SHALL use a similarity threshold of 0.25 (reduced from 0.30 used with the Pre_Trained_Model) to account for the domain-adapted embedding space, improving recall on Rwandan legal queries.
8. THE evaluation script (`train_model.py`) SHALL produce a before/after comparison showing Training_Metrics for: (a) the TF-IDF baseline, (b) the Pre_Trained_Model without fine-tuning, and (c) the Trained_Model, and SHALL save this comparison to `backend/app/models/trained/evaluation_results.json`.
9. WHEN the Trained_Model achieves accuracy ≥ 0.70 and F1-score ≥ 0.65 on the held-out test set, THE Model_Card SHALL record the model as meeting the minimum performance threshold for production deployment.
10. FOR ALL valid query strings, the Retrieval_Engine using the Trained_Model SHALL return results at least as relevant as the Pre_Trained_Model on the labelled evaluation set (non-regression property), measured by MRR not decreasing by more than 0.05 compared to the Pre_Trained_Model baseline.

---

### Requirement 5: Chat UI Rebuild (Objective 5)

> **Objective traceability:** O5 — *"Design and implement a user-friendly intelligent legal chatbot system."*

**User Story:** As a user (citizen, law student, or professional lawyer), I want the chat interface to clearly reflect the improved AI capabilities, show which model is powering my responses, and provide a more informative and accessible experience, so that I can trust and effectively use the system.

#### Acceptance Criteria

1. THE Chat_UI SHALL display a model indicator badge showing whether the active Retrieval_Engine is using the Trained_Model or the Pre_Trained_Model, so that users can see the AI capability level.
2. WHEN a response is generated, THE Chat_UI SHALL display the retrieval source (`semantic`, `tfidf`, or `hybrid`) and the domain label (e.g., "⚖️ Criminal Law") alongside the response, so that users understand the basis of the answer.
3. THE Chat_UI SHALL display the active Session_Role as a persistent visible label throughout the session, and SHALL show a role-specific welcome message on the empty state screen.
4. WHEN a response includes citations, THE Chat_UI SHALL render each citation as a styled chip showing the law name and article number, with a tooltip displaying the full citation text on hover or focus.
5. WHEN a response includes judicial cases (for `law_student` or `professional_lawyer` roles), THE Chat_UI SHALL render each case in a distinct card showing case name, court, year, and holding summary.
6. THE Chat_UI SHALL provide a "Suggested Questions" autocomplete dropdown that appears when the user has typed at least 2 characters, showing role-specific question suggestions drawn from the Legal_Dataset.
7. WHEN a user submits a query, THE Chat_UI SHALL display a loading indicator with the text "Searching legal database" and animated dots until the response is received.
8. THE Chat_UI SHALL display a legal disclaimer on every assistant response informing the user that the information is not certified legal advice.
9. WHEN a guest user has 1 or fewer free queries remaining, THE Chat_UI SHALL display a non-blocking notice showing the number of remaining queries and a link to the registration page.
10. THE Chat_UI SHALL be responsive and usable on both desktop and mobile viewports without horizontal scrolling, with the input bar fixed at the bottom of the viewport.
11. WHEN a response is received, THE Chat_UI SHALL render it within 3 seconds of the query being submitted under normal network conditions, as perceived latency directly affects usability.
12. THE Chat_UI SHALL allow authenticated users to rate each response as helpful (👍) or not helpful (👎), and SHALL display the submitted rating in place of the rating buttons after a rating is submitted.
13. WHEN a user clicks "Speak to a lawyer", THE Chat_UI SHALL display escalation contact information categorised by the domain of the last response (e.g., GBV contacts, land law contacts), rather than a single generic list.

---

### Requirement 6: Admin Dashboard — Model Metrics and Training Evidence (Objective 5)

> **Objective traceability:** O5 — *"Design and implement a user-friendly intelligent legal chatbot system."*

**User Story:** As an administrator or researcher, I want the admin dashboard to display training metrics, model status, and retrieval performance evidence, so that the system's AI capabilities and research outcomes are transparent and auditable.

#### Acceptance Criteria

1. THE Admin_Dashboard SHALL include a "Model" tab that displays the current Model_Card contents: model name, fine-tuning status (`applied: true/false`), training date, dataset size, number of epochs, loss function, and Training_Metrics (accuracy, precision, recall, F1-score).
2. WHEN Training_Metrics are available in `backend/app/models/trained/evaluation_results.json`, THE Admin_Dashboard SHALL render them as a metrics grid with labelled cards for accuracy, precision, recall, and F1-score, each showing the value as a percentage.
3. THE Admin_Dashboard SHALL include an "Evaluate" tab that allows an administrator to trigger the Baseline_Evaluator and display the resulting comparison report showing TF-IDF vs semantic (Pre_Trained_Model) vs semantic (Trained_Model) metrics side by side.
4. WHEN the evaluation comparison report is displayed, THE Admin_Dashboard SHALL highlight the best-performing mode for each metric (MRR, Recall@5, latency, no-match rate) with a visual indicator.
5. THE Admin_Dashboard SHALL display a "Dataset Quality" panel showing: total entry count, count per domain, overall field completeness percentage, and the number of judicial decisions loaded.
6. THE Admin_Dashboard SHALL display a domain breakdown table showing query volume, helpful/not-helpful rating counts, and no-match rate per domain, updated within 60 seconds of a query being logged.
7. WHEN the no-match rate for any domain exceeds 20% over a 7-day period, THE Admin_Dashboard SHALL highlight that domain with a visual warning indicator.
8. THE Admin_Dashboard SHALL allow an administrator to switch the active retrieval mode (`tfidf`, `semantic`, `hybrid`) with the change taking effect within 5 seconds without restarting the service.
9. WHEN the Trained_Model is not present at `backend/app/models/trained/`, THE Admin_Dashboard SHALL display a prominent notice on the "Model" tab instructing the administrator to run `train_model.py` or the Colab notebook to generate the trained model artefacts.
10. THE Admin_Dashboard SHALL display the Embedding_Cache status (present/absent, size in entries, last computed timestamp) so that administrators can verify the cache is aligned with the active model.
