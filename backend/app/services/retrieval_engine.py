"""
Retrieval Engine with Semantic Search, TF-IDF, and Hybrid modes.
Implements Requirement 2: Improved Retrieval Pipeline with Semantic Search.
"""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os
import pickle

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False


class RetrievalEngine:
    def __init__(self, dataset, mode='semantic'):
        """
        Initialize retrieval engine.
        
        Args:
            dataset: List of legal dataset entries
            mode: 'semantic' | 'tfidf' | 'hybrid'
        """
        self.dataset = dataset
        self.mode = mode
        self.embedding_model = None
        self.embeddings_cache = None
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None
        
        # Initialize based on mode
        if mode in ['semantic', 'hybrid'] and SENTENCE_TRANSFORMERS_AVAILABLE:
            self._init_semantic()
        if mode in ['tfidf', 'hybrid']:
            self._init_tfidf()
    
    def _init_semantic(self):
        """Initialize semantic search with sentence transformers."""
        cache_path = 'app/data/embeddings_cache.pkl'
        
        # Load or create embedding model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Try to load cached embeddings
        if os.path.exists(cache_path):
            try:
                with open(cache_path, 'rb') as f:
                    cache_data = pickle.load(f)
                    if len(cache_data) == len(self.dataset):
                        self.embeddings_cache = cache_data
                        print(f"✓ Loaded {len(self.embeddings_cache)} cached embeddings")
                        return
            except Exception as e:
                print(f"Warning: Could not load embedding cache: {e}")
        
        # Compute embeddings
        print("Computing embeddings for dataset...")
        texts = [f"{item.get('user_question', '')} {item.get('simplified_answer', '')}" 
                 for item in self.dataset]
        self.embeddings_cache = self.embedding_model.encode(texts, show_progress_bar=True)
        
        # Save cache
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, 'wb') as f:
                pickle.dump(self.embeddings_cache, f)
            print(f"✓ Saved embeddings cache to {cache_path}")
        except Exception as e:
            print(f"Warning: Could not save embedding cache: {e}")
    
    def _init_tfidf(self):
        """Initialize TF-IDF vectorizer."""
        texts = [f"{item.get('user_question', '')} {item.get('simplified_answer', '')}" 
                 for item in self.dataset]
        self.tfidf_vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
    
    def search(self, query, top_k=5, role='citizen'):
        """
        Search for relevant legal provisions.
        
        Args:
            query: User query string
            top_k: Number of results to return
            role: User role for filtering
            
        Returns:
            List of matched dataset entries with scores
        """
        if self.mode == 'semantic':
            return self._semantic_search(query, top_k, role)
        elif self.mode == 'tfidf':
            return self._tfidf_search(query, top_k, role)
        elif self.mode == 'hybrid':
            return self._hybrid_search(query, top_k, role)
        else:
            # Fallback to TF-IDF
            return self._tfidf_search(query, top_k, role)
    
    def _semantic_search(self, query, top_k, role):
        """Semantic search using embeddings."""
        if not SENTENCE_TRANSFORMERS_AVAILABLE or self.embedding_model is None:
            # Fallback to TF-IDF
            return self._tfidf_search(query, top_k, role)
        
        # Encode query
        query_embedding = self.embedding_model.encode([query])[0]
        
        # Compute similarities
        similarities = cosine_similarity([query_embedding], self.embeddings_cache)[0]
        
        # Get top-k indices above threshold
        threshold = 0.25  # Lowered for better recall
        results = []
        for idx, score in enumerate(similarities):
            if score >= threshold:
                item = self.dataset[idx].copy()
                item['score'] = float(score)
                item['retrieval_source'] = 'semantic'
                results.append(item)
        
        # Sort by score and return top-k
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def _tfidf_search(self, query, top_k, role):
        """TF-IDF based search."""
        if self.tfidf_vectorizer is None:
            self._init_tfidf()
        
        # Transform query
        query_vec = self.tfidf_vectorizer.transform([query])
        
        # Compute similarities
        similarities = cosine_similarity(query_vec, self.tfidf_matrix)[0]
        
        # Get top-k results
        threshold = 0.1
        results = []
        for idx, score in enumerate(similarities):
            if score >= threshold:
                item = self.dataset[idx].copy()
                item['score'] = float(score)
                item['retrieval_source'] = 'tfidf'
                results.append(item)
        
        # Sort and return top-k
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def _hybrid_search(self, query, top_k, role):
        """Hybrid search combining TF-IDF and semantic."""
        # Get results from both methods
        semantic_results = self._semantic_search(query, top_k * 2, role)
        tfidf_results = self._tfidf_search(query, top_k * 2, role)
        
        # Combine scores with weights
        combined = {}
        for item in semantic_results:
            item_id = item.get('id', item.get('user_question'))
            combined[item_id] = {
                'item': item,
                'semantic_score': item['score'],
                'tfidf_score': 0.0
            }
        
        for item in tfidf_results:
            item_id = item.get('id', item.get('user_question'))
            if item_id in combined:
                combined[item_id]['tfidf_score'] = item['score']
            else:
                combined[item_id] = {
                    'item': item,
                    'semantic_score': 0.0,
                    'tfidf_score': item['score']
                }
        
        # Compute weighted scores (0.6 semantic + 0.4 tfidf)
        results = []
        for item_id, data in combined.items():
            final_score = 0.6 * data['semantic_score'] + 0.4 * data['tfidf_score']
            item = data['item'].copy()
            item['score'] = final_score
            item['retrieval_source'] = 'hybrid'
            results.append(item)
        
        # Sort and return top-k
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def set_mode(self, mode):
        """Change retrieval mode dynamically."""
        if mode not in ['semantic', 'tfidf', 'hybrid']:
            raise ValueError(f"Invalid mode: {mode}")
        
        self.mode = mode
        
        # Initialize components if needed
        if mode in ['semantic', 'hybrid'] and self.embedding_model is None:
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                self._init_semantic()
        if mode in ['tfidf', 'hybrid'] and self.tfidf_vectorizer is None:
            self._init_tfidf()
    
    def recompute_embeddings(self):
        """Recompute embeddings when dataset is updated."""
        if SENTENCE_TRANSFORMERS_AVAILABLE and self.embedding_model:
            self._init_semantic()
