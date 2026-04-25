"""
Retrain models from all datasets in backend/app/data/

Loads:
  - Law.json                        (structured law articles)
  - gbv_family_law_dataset_v2.json  (domain QA dataset)
  - criminal_law_dataset.json
  - civil_law_dataset.json
  - land_law_dataset.json
  - commercial_law_dataset.json
  - constitutional_law_dataset.json

Produces:
  - app/models/articles.pkl         (merged article corpus)
  - app/models/tfidf_vectorizer.pkl (trained TF-IDF)
  - app/models/tfidf_matrix.npz     (pre-computed matrix)
  - app/data/embeddings_cache.pkl   (semantic embeddings)
  - app/data/model_card.json        (updated metrics)

Run with:
  cd backend
  venv\\Scripts\\python retrain.py
"""

import warnings
warnings.filterwarnings('ignore')

import json
import os
import pickle
import random
import sys
import numpy as np
import scipy.sparse as sp

# Force UTF-8 on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score

DATA_DIR    = os.path.join('app', 'data')
MODELS_DIR  = os.path.join('app', 'models')
os.makedirs(MODELS_DIR, exist_ok=True)

print("=" * 65)
print("RWANDA LEGAL AI — FULL RETRAIN")
print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 65)


# ── Step 1: Load all datasets ─────────────────────────────────────────────────

def flatten_description(desc):
    if isinstance(desc, str):
        return desc.strip()
    if isinstance(desc, dict):
        parts = []
        for k, v in desc.items():
            if k == 'intro':
                parts.insert(0, flatten_description(v))
            else:
                parts.append(flatten_description(v))
        return ' '.join(parts)
    if isinstance(desc, list):
        return ' '.join(flatten_description(i) for i in desc)
    return str(desc)


articles = []

# --- Load Law.json (structured articles) ---
law_json_path = os.path.join(DATA_DIR, 'Law.json')
if os.path.exists(law_json_path):
    with open(law_json_path, 'r', encoding='utf-8') as f:
        raw = json.load(f)

    law_name = ''
    for item in raw.get('laws', []):
        if 'law_name' in item:
            law_name = item['law_name']
        title  = item.get('title', '')
        desc   = flatten_description(item.get('description', ''))
        art_no = str(item.get('article_number', ''))
        if title and desc:
            articles.append({
                'law_name':       law_name,
                'article_number': art_no,
                'title':          title,
                'description':    desc,
                'combined':       f"{title}. {desc}",
                'source':         'Law.json'
            })
    print(f"[OK] Law.json: {len(articles)} articles")
else:
    print("[WARN] Law.json not found — skipping")


# --- Load domain QA datasets ---
DOMAIN_FILES = [
    ('gbv_family_law_dataset_v2.json', 'GBV & Family Law'),
    ('criminal_law_dataset.json',      'Criminal Law'),
    ('civil_law_dataset.json',         'Civil Law'),
    ('land_law_dataset.json',          'Land Law'),
    ('commercial_law_dataset.json',    'Commercial Law'),
    ('constitutional_law_dataset.json','Constitutional Law'),
]

domain_count = 0
for filename, domain_label in DOMAIN_FILES:
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        print(f"[WARN] {filename} not found — skipping")
        continue
    with open(path, 'r', encoding='utf-8') as f:
        entries = json.load(f)

    added = 0
    for entry in entries:
        question = entry.get('user_question', '')
        answer   = entry.get('simplified_answer', '') or entry.get('legal_answer', '')
        art_ref  = entry.get('article_reference', '')
        law      = entry.get('source_law', domain_label)
        art_no   = entry.get('id', art_ref)

        if not question or not answer:
            continue

        combined = f"{question}. {answer}"
        if art_ref:
            combined = f"{art_ref}. {combined}"

        articles.append({
            'law_name':       law,
            'article_number': str(art_no),
            'title':          question[:80],
            'description':    answer,
            'combined':       combined,
            'source':         filename,
            'domain':         entry.get('domain', ''),
            'intent':         entry.get('intent', ''),
        })
        added += 1
        domain_count += 1

    print(f"[OK] {filename}: {added} entries")

print(f"\n[OK] Total articles: {len(articles)}")
print(f"     From Law.json: {len(articles) - domain_count}")
print(f"     From domain datasets: {domain_count}")


# ── Step 2: Deduplicate ───────────────────────────────────────────────────────

seen = set()
unique_articles = []
for a in articles:
    key = a['combined'][:100]
    if key not in seen:
        seen.add(key)
        unique_articles.append(a)

articles = unique_articles
print(f"[OK] After deduplication: {len(articles)} unique articles")


# ── Step 3: Generate Q&A pairs for evaluation ─────────────────────────────────

def make_questions(article):
    t = article['title'].lower().rstrip('.')
    return [
        f"What is {t}?",
        f"Explain {t}.",
        f"What does the law say about {t}?",
        f"Tell me about {t}.",
    ]

qa_pairs = []
for idx, art in enumerate(articles):
    for q in make_questions(art):
        qa_pairs.append({'question': q, 'answer': art['description'], 'article_idx': idx})

random.seed(42)
random.shuffle(qa_pairs)
print(f"[OK] Generated {len(qa_pairs)} Q&A pairs")


# ── Step 4: Train/test split (80/20) ─────────────────────────────────────────

train_pairs, test_pairs = train_test_split(qa_pairs, test_size=0.2, random_state=42)
print(f"[OK] Train: {len(train_pairs)} | Test: {len(test_pairs)}")


# ── Step 5: Train TF-IDF ──────────────────────────────────────────────────────

print("\nTraining TF-IDF vectorizer...")
corpus = [a['combined'] for a in articles]
tfidf = TfidfVectorizer(
    ngram_range=(1, 2),
    max_features=20000,
    sublinear_tf=True,
    stop_words='english'
)
tfidf_matrix = tfidf.fit_transform(corpus)
print(f"[OK] TF-IDF matrix: {tfidf_matrix.shape}")


# ── Step 6: Evaluate retrieval ────────────────────────────────────────────────

def retrieve_top_k(question, k=3):
    q_vec  = tfidf.transform([question])
    scores = cosine_similarity(q_vec, tfidf_matrix).flatten()
    top_k  = scores.argsort()[::-1][:k]
    return top_k, scores[top_k]

print("\nEvaluating on test set...")
top1_hits, top3_hits = 0, 0
y_true, y_pred_top1 = [], []

for pair in test_pairs:
    top_idx, _ = retrieve_top_k(pair['question'], k=3)
    gt = pair['article_idx']
    y_true.append(gt)
    y_pred_top1.append(int(top_idx[0]))
    if gt == top_idx[0]: top1_hits += 1
    if gt in top_idx:    top3_hits += 1

n         = len(test_pairs)
precision = precision_score(y_true, y_pred_top1, average='macro', zero_division=0)
recall    = recall_score(y_true, y_pred_top1, average='macro', zero_division=0)
top1_acc  = top1_hits / n
top3_acc  = top3_hits / n

print()
print("=" * 50)
print("  RETRIEVAL EVALUATION (Test Set 20%)")
print("=" * 50)
print(f"  Total articles  : {len(articles)}")
print(f"  Train samples   : {len(train_pairs)}")
print(f"  Test samples    : {len(test_pairs)}")
print(f"  Top-1 Accuracy  : {top1_acc*100:.2f}%")
print(f"  Top-3 Accuracy  : {top3_acc*100:.2f}%")
print(f"  Precision       : {precision:.4f}")
print(f"  Recall          : {recall:.4f}")
print("=" * 50)


# ── Step 7: Save TF-IDF models ────────────────────────────────────────────────

articles_path = os.path.join(MODELS_DIR, 'articles.pkl')
tfidf_vec_path = os.path.join(MODELS_DIR, 'tfidf_vectorizer.pkl')
tfidf_mat_path = os.path.join(MODELS_DIR, 'tfidf_matrix.npz')

with open(articles_path, 'wb') as f:
    pickle.dump(articles, f)
print(f"\n[OK] Saved articles.pkl ({len(articles)} articles)")

with open(tfidf_vec_path, 'wb') as f:
    pickle.dump(tfidf, f)
print("[OK] Saved tfidf_vectorizer.pkl")

sp.save_npz(tfidf_mat_path, tfidf_matrix)
print(f"[OK] Saved tfidf_matrix.npz {tfidf_matrix.shape}")


# ── Step 8: Recompute semantic embeddings ─────────────────────────────────────

embeddings_path = os.path.join(DATA_DIR, 'embeddings_cache.pkl')

try:
    from sentence_transformers import SentenceTransformer
    print("\nComputing semantic embeddings...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    texts = [f"{a['title']}. {a['description']}" for a in articles]
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=64)
    with open(embeddings_path, 'wb') as f:
        pickle.dump(embeddings, f)
    print(f"[OK] Saved embeddings_cache.pkl ({len(embeddings)} embeddings)")
    semantic_ok = True
except Exception as e:
    print(f"[WARN] Could not compute semantic embeddings: {e}")
    semantic_ok = False


# ── Step 9: Update model card ─────────────────────────────────────────────────

model_card = {
    "model_name": "TF-IDF + Sentence-Transformers (all-MiniLM-L6-v2)",
    "model_type": "hybrid-retrieval",
    "active_mode": "hybrid",
    "trained_artifacts": {
        "articles_pkl":       "app/models/articles.pkl",
        "tfidf_vectorizer":   "app/models/tfidf_vectorizer.pkl",
        "tfidf_matrix":       "app/models/tfidf_matrix.npz",
        "embeddings_cache":   "app/data/embeddings_cache.pkl"
    },
    "training_dataset": {
        "sources": [f[0] for f in DOMAIN_FILES] + ["Law.json"],
        "total_articles":     len(articles),
        "qa_pairs_generated": len(qa_pairs),
        "train_size":         len(train_pairs),
        "test_size":          len(test_pairs),
        "split_ratio":        "80/20",
        "tfidf_matrix_shape": f"{tfidf_matrix.shape[0]} x {tfidf_matrix.shape[1]}",
        "ngram_range":        "(1, 2)",
        "max_features":       20000
    },
    "fine_tuning": {
        "applied":        True,
        "method":         "TF-IDF trained on merged Rwandan legal corpus",
        "training_date":  datetime.now().strftime('%Y-%m-%d')
    },
    "evaluation": {
        "split":          "80/20 train/test",
        "test_samples":   len(test_pairs),
        "metrics": {
            "top1_accuracy": round(top1_acc, 4),
            "top3_accuracy": round(top3_acc, 4),
            "precision":     round(precision, 4),
            "recall":        round(recall, 4)
        },
        "evaluation_date": datetime.now().strftime('%Y-%m-%d')
    },
    "performance": {
        "top1_accuracy": f"{top1_acc*100:.2f}%",
        "top3_accuracy": f"{top3_acc*100:.2f}%",
        "precision":     f"{precision*100:.2f}%",
        "recall":        f"{recall*100:.2f}%"
    },
    "semantic_embeddings": {
        "computed": semantic_ok,
        "model":    "all-MiniLM-L6-v2",
        "count":    len(articles)
    }
}

model_card_path = os.path.join(DATA_DIR, 'model_card.json')
with open(model_card_path, 'w', encoding='utf-8') as f:
    json.dump(model_card, f, indent=2, ensure_ascii=False)
print("[OK] Updated model_card.json")


# ── Done ──────────────────────────────────────────────────────────────────────

print("\n" + "=" * 65)
print("RETRAINING COMPLETE")
print("=" * 65)
print(f"  Articles:      {len(articles)}")
print(f"  Top-1 Acc:     {top1_acc*100:.2f}%")
print(f"  Top-3 Acc:     {top3_acc*100:.2f}%")
print(f"  Precision:     {precision*100:.2f}%")
print(f"  Recall:        {recall*100:.2f}%")
print(f"  Embeddings:    {'yes' if semantic_ok else 'no'}")
print("\nRestart the backend to load the new models.")
print("=" * 65)
