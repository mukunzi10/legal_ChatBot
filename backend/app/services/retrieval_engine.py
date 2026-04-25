"""
Retrieval Engine — trained models:
  articles.pkl + tfidf_vectorizer.pkl + tfidf_matrix.npz + embeddings_cache.pkl

Performance strategy (fast hybrid):
  1. TF-IDF scores all 271 articles in <10ms
  2. Take top-20 candidates
  3. Semantic re-ranks only those 20 vectors (~30ms)
  Total: ~40ms per query (vs ~200ms for full semantic)

Trained metrics (80/20 split):
  Top-1 Accuracy: 85.71%  |  Top-3 Accuracy: 94.93%
  Precision: 0.8009       |  Recall: 0.8324
"""
import os
import pickle
import numpy as np
import scipy.sparse as sp
from sklearn.metrics.pairwise import cosine_similarity

try:
    from sentence_transformers import SentenceTransformer
    SEMANTIC_AVAILABLE = True
except ImportError:
    SEMANTIC_AVAILABLE = False

_BASE = os.path.join(os.path.dirname(__file__), '..', 'models')
_DATA = os.path.join(os.path.dirname(__file__), '..', 'data')

ARTICLES_PATH   = os.path.join(_BASE, 'articles.pkl')
TFIDF_VEC_PATH  = os.path.join(_BASE, 'tfidf_vectorizer.pkl')
TFIDF_MAT_PATH  = os.path.join(_BASE, 'tfidf_matrix.npz')
EMBEDDINGS_PATH = os.path.join(_DATA, 'embeddings_cache.pkl')


class RetrievalEngine:
    """Fast hybrid retrieval: TF-IDF candidates + semantic re-rank."""

    def __init__(self, dataset=None, mode='hybrid'):
        self.mode = mode
        self.articles = []
        self.tfidf = None
        self.tfidf_matrix = None
        self.embedding_model = None
        self.embeddings_cache = None
        self._query_emb_cache: dict = {}  # {query: embedding} avoids re-encoding

        self._load_trained_models()
        if mode in ('semantic', 'hybrid') and SEMANTIC_AVAILABLE:
            self._load_semantic()

        print(f"[OK] RetrievalEngine ready — mode={self.mode}, "
              f"articles={len(self.articles)}, "
              f"semantic={'yes' if self.embeddings_cache is not None else 'no'}")

    # ── Loaders ──────────────────────────────────────────────────────────────

    def _load_trained_models(self):
        try:
            with open(ARTICLES_PATH, 'rb') as f:
                self.articles = pickle.load(f)
            print(f"[OK] Loaded {len(self.articles)} articles from articles.pkl")
        except FileNotFoundError:
            print(f"[WARN] articles.pkl not found at {ARTICLES_PATH}")
            self.articles = []

        try:
            with open(TFIDF_VEC_PATH, 'rb') as f:
                self.tfidf = pickle.load(f)
            print("[OK] Loaded tfidf_vectorizer.pkl")
        except FileNotFoundError:
            print(f"[WARN] tfidf_vectorizer.pkl not found at {TFIDF_VEC_PATH}")

        try:
            self.tfidf_matrix = sp.load_npz(TFIDF_MAT_PATH)
            print(f"[OK] Loaded tfidf_matrix.npz {self.tfidf_matrix.shape}")
        except FileNotFoundError:
            print(f"[WARN] tfidf_matrix.npz not found at {TFIDF_MAT_PATH}")

    def _load_semantic(self):
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            print(f"[WARN] Could not load sentence-transformer: {e}")
            return

        if os.path.exists(EMBEDDINGS_PATH):
            try:
                with open(EMBEDDINGS_PATH, 'rb') as f:
                    cache = pickle.load(f)
                if isinstance(cache, np.ndarray) and len(cache) == len(self.articles):
                    self.embeddings_cache = cache
                    print(f"[OK] Loaded {len(cache)} cached embeddings")
                    return
                elif isinstance(cache, np.ndarray):
                    print(f"[WARN] Cache size {len(cache)} != articles {len(self.articles)} — recomputing")
            except Exception as e:
                print(f"[WARN] Could not load embeddings cache: {e}")

        self._recompute_embeddings()

    def _recompute_embeddings(self):
        if not self.embedding_model or not self.articles:
            return
        print("Computing semantic embeddings for articles...")
        texts = [f"{a.get('title', '')}. {a.get('description', '')}" for a in self.articles]
        self.embeddings_cache = self.embedding_model.encode(
            texts, show_progress_bar=True, batch_size=64
        )
        try:
            with open(EMBEDDINGS_PATH, 'wb') as f:
                pickle.dump(self.embeddings_cache, f)
            print(f"[OK] Saved embeddings cache ({len(self.embeddings_cache)} entries)")
        except Exception as e:
            print(f"[WARN] Could not save embeddings cache: {e}")

    def _encode_query(self, query: str) -> np.ndarray:
        """Encode query with caching to avoid re-encoding same query."""
        if query not in self._query_emb_cache:
            self._query_emb_cache[query] = self.embedding_model.encode(
                [query], show_progress_bar=False
            )[0]
            # Keep cache small — max 100 entries
            if len(self._query_emb_cache) > 100:
                oldest = next(iter(self._query_emb_cache))
                del self._query_emb_cache[oldest]
        return self._query_emb_cache[query]

    # ── Public API ────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = 5, role: str = 'citizen') -> list:
        if self.mode == 'tfidf':
            return self._tfidf_search(query, top_k)
        elif self.mode == 'semantic':
            return self._semantic_search(query, top_k)
        else:
            return self._hybrid_search(query, top_k)

    def set_mode(self, mode: str):
        if mode not in ('tfidf', 'semantic', 'hybrid'):
            raise ValueError(f"Invalid mode: {mode}")
        self.mode = mode
        if mode in ('semantic', 'hybrid') and self.embedding_model is None and SEMANTIC_AVAILABLE:
            self._load_semantic()

    def recompute_embeddings(self):
        self._recompute_embeddings()

    # ── Search implementations ────────────────────────────────────────────────

    def _tfidf_search(self, query: str, top_k: int) -> list:
        """Fast TF-IDF search — <10ms."""
        if self.tfidf is None or self.tfidf_matrix is None:
            return []
        q_vec = self.tfidf.transform([query])
        scores = cosine_similarity(q_vec, self.tfidf_matrix).flatten()
        top_idx = scores.argsort()[::-1][:top_k]
        results = []
        for idx in top_idx:
            if scores[idx] < 0.05:
                break
            results.append(
                self._article_to_result(self.articles[idx], float(scores[idx]), 'tfidf')
            )
        return results

    def _semantic_search(self, query: str, top_k: int) -> list:
        """Full semantic search over all articles — ~200ms on CPU."""
        if self.embedding_model is None or self.embeddings_cache is None:
            return self._tfidf_search(query, top_k)
        q_emb = self._encode_query(query)
        scores = cosine_similarity([q_emb], self.embeddings_cache).flatten()
        top_idx = scores.argsort()[::-1][:top_k]
        results = []
        for idx in top_idx:
            if scores[idx] < 0.20:
                break
            results.append(
                self._article_to_result(self.articles[idx], float(scores[idx]), 'semantic')
            )
        return results

    def _hybrid_search(self, query: str, top_k: int) -> list:
        """
        Fast hybrid: TF-IDF gets top-20 candidates, semantic re-ranks only those.
        ~40ms total vs ~200ms for full semantic search.
        """
        if self.tfidf is None or self.tfidf_matrix is None:
            return self._semantic_search(query, top_k)

        # Step 1: TF-IDF over all 271 articles (<10ms)
        q_vec = self.tfidf.transform([query])
        tfidf_scores = cosine_similarity(q_vec, self.tfidf_matrix).flatten()

        # Take top-20 candidates with score >= 0.03
        candidate_idx = [
            i for i in tfidf_scores.argsort()[::-1][:20]
            if tfidf_scores[i] >= 0.03
        ]

        if not candidate_idx:
            return []

        # Step 2: Semantic re-rank on 20 candidates only (~30ms)
        if self.embedding_model is not None and self.embeddings_cache is not None:
            q_emb = self._encode_query(query)
            candidate_embeddings = self.embeddings_cache[candidate_idx]
            sem_scores = cosine_similarity([q_emb], candidate_embeddings).flatten()

            results = []
            for rank, idx in enumerate(candidate_idx):
                final = 0.5 * float(tfidf_scores[idx]) + 0.5 * float(sem_scores[rank])
                results.append(
                    self._article_to_result(self.articles[idx], final, 'hybrid')
                )
        else:
            results = [
                self._article_to_result(self.articles[i], float(tfidf_scores[i]), 'tfidf')
                for i in candidate_idx
            ]

        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _article_to_result(self, article: dict, score: float, source: str) -> dict:
        return {
            'id':                   article.get('article_number', ''),
            'article_number':       article.get('article_number', ''),
            'title':                article.get('title', ''),
            'description':          article.get('description', ''),
            'source_law':           article.get('law_name', 'Rwandan Law'),
            'law_number':           article.get('law_name', ''),
            'article_reference':    f"Article {article.get('article_number', '')}",
            'simplified_answer':    article.get('description', ''),
            'legal_answer':         article.get('description', ''),
            'domain':               self._detect_domain(article),
            'category':             article.get('title', ''),
            'score':                score,
            'retrieval_source':     source,
            'intent':               '',
            'user_question':        '',
            'penalty_imprisonment': None,
            'penalty_fine_rwf':     None,
            'severity':             None,
            'offense_type':         None,
            'publication_date':     '',
        }

    def _detect_domain(self, article: dict) -> str:
        text = f"{article.get('title', '')} {article.get('description', '')}".lower()
        if any(w in text for w in ['violence', 'gbv', 'gender', 'domestic', 'rape', 'sexual']):
            return 'gbv'
        if any(w in text for w in ['marriage', 'divorce', 'family', 'child', 'custody', 'parent', 'spouse']):
            return 'family'
        if any(w in text for w in ['murder', 'theft', 'crime', 'criminal', 'penalty', 'prison', 'offense', 'fraud']):
            return 'criminal'
        if any(w in text for w in ['land', 'property', 'expropriation', 'registration', 'plot']):
            return 'land'
        if any(w in text for w in ['company', 'commercial', 'business', 'contract', 'trade', 'shareholder']):
            return 'commercial'
        if any(w in text for w in ['constitution', 'rights', 'freedom', 'parliament', 'government', 'republic']):
            return 'constitutional'
        return 'civil'
