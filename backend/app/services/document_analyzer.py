"""
Document Analyzer for legal document analysis.
Implements Requirement 5: Legal Document Analysis.
"""
import re
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False


class DocumentAnalyzer:
    """Analyzes uploaded legal documents."""
    
    def __init__(self, retrieval_engine):
        """
        Initialize with retrieval engine for clause matching.
        
        Args:
            retrieval_engine: RetrievalEngine instance
        """
        self.retrieval_engine = retrieval_engine
    
    def analyze(self, file_bytes, filename, role='citizen'):
        """
        Analyze a legal document.
        
        Args:
            file_bytes: Document file bytes
            filename: Original filename
            role: User role
            
        Returns:
            Analysis result dict
        """
        # Extract text
        try:
            text = self._extract_text(file_bytes, filename)
        except Exception as e:
            return {
                'error': f'Failed to extract text: {str(e)}',
                'success': False
            }
        
        if not text or len(text.strip()) < 50:
            return {
                'error': 'Document appears to be empty or too short',
                'success': False
            }
        
        # Classify document type
        doc_type, confidence = self._classify_document(text)
        
        # Extract key clauses
        clauses = self._extract_clauses(text)
        
        # Match clauses to Rwandan law
        matched_provisions = self._match_clauses(clauses, role)
        
        # Generate summary
        summary = self._generate_summary(text, doc_type, role)
        
        # Check for Kinyarwanda
        has_kinyarwanda = self._detect_kinyarwanda(text)
        
        result = {
            'success': True,
            'document_type': doc_type,
            'confidence': confidence,
            'clauses': clauses[:10],  # Max 10 clauses
            'matched_provisions': matched_provisions,
            'summary': summary,
            'kinyarwanda_detected': has_kinyarwanda
        }
        
        if has_kinyarwanda:
            result['note'] = 'Kinyarwanda text detected. Processing accuracy may be lower than English.'
        
        return result
    
    def _extract_text(self, file_bytes, filename):
        """Extract text from PDF or TXT file."""
        if filename.lower().endswith('.txt'):
            # Plain text file
            try:
                return file_bytes.decode('utf-8')
            except:
                return file_bytes.decode('latin-1')
        
        elif filename.lower().endswith('.pdf'):
            # PDF file
            if not PYMUPDF_AVAILABLE:
                raise Exception('PDF support not available. Install PyMuPDF.')
            
            # Open PDF from bytes
            doc = fitz.open(stream=file_bytes, filetype='pdf')
            text = ''
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        
        else:
            raise Exception(f'Unsupported file format: {filename}')
    
    def _classify_document(self, text):
        """
        Classify document type.
        
        Returns:
            Tuple of (type, confidence)
        """
        text_lower = text.lower()
        
        # Keywords for each document type
        patterns = {
            'contract': ['agreement', 'contract', 'party', 'whereas', 'consideration', 'terms and conditions'],
            'court_ruling': ['judgment', 'ruling', 'court', 'plaintiff', 'defendant', 'hereby orders'],
            'statute': ['article', 'chapter', 'section', 'law', 'regulation', 'official gazette'],
            'petition': ['petition', 'petitioner', 'respectfully', 'prayer', 'relief sought']
        }
        
        scores = {}
        for doc_type, keywords in patterns.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            scores[doc_type] = score
        
        # Get best match
        if max(scores.values()) == 0:
            return 'unknown', 0.0
        
        best_type = max(scores, key=scores.get)
        confidence = min(scores[best_type] / len(patterns[best_type]), 1.0)
        
        return best_type, round(confidence, 2)
    
    def _extract_clauses(self, text):
        """Extract key legal clauses from text."""
        clauses = []
        
        # Split into sentences
        sentences = re.split(r'[.!?]\s+', text)
        
        # Keywords indicating legal clauses
        legal_keywords = [
            'shall', 'must', 'may', 'entitled', 'liable', 'obligation',
            'right', 'duty', 'penalty', 'fine', 'imprisonment', 'damages',
            'article', 'section', 'clause', 'provision', 'pursuant'
        ]
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20 or len(sentence) > 500:
                continue
            
            # Check if sentence contains legal keywords
            sentence_lower = sentence.lower()
            if any(kw in sentence_lower for kw in legal_keywords):
                clauses.append(sentence)
        
        return clauses[:10]  # Return top 10
    
    def _match_clauses(self, clauses, role):
        """Match extracted clauses to Rwandan law provisions."""
        matched = []
        
        for clause in clauses[:5]:  # Match top 5 clauses
            # Search for matching provisions
            results = self.retrieval_engine.search(clause, top_k=3, role=role)
            
            if results:
                matched.append({
                    'clause': clause,
                    'matches': [{
                        'law': r.get('source_law', ''),
                        'article': r.get('article_reference', ''),
                        'relevance': round(r.get('score', 0.0), 2),
                        'summary': r.get('simplified_answer', '')[:200]
                    } for r in results]
                })
        
        return matched
    
    def _generate_summary(self, text, doc_type, role):
        """Generate a plain-language summary."""
        # Simple extractive summary
        sentences = re.split(r'[.!?]\s+', text)
        
        # Get first few sentences as summary
        summary_sentences = []
        char_count = 0
        for sentence in sentences:
            if char_count > 300:
                break
            summary_sentences.append(sentence.strip())
            char_count += len(sentence)
        
        summary = '. '.join(summary_sentences[:3])
        
        if role == 'citizen':
            prefix = f"This appears to be a {doc_type.replace('_', ' ')}. "
            return prefix + summary[:200] + '...'
        else:
            return summary[:400] + '...'
    
    def _detect_kinyarwanda(self, text):
        """Detect if text contains Kinyarwanda."""
        # Simple heuristic: check for common Kinyarwanda words
        kinyarwanda_words = [
            'amategeko', 'itegeko', 'ingingo', 'igihugu', 'uburenganzira',
            'inshingano', 'icyaha', 'igihano', 'urukiko', 'umucamanza'
        ]
        
        text_lower = text.lower()
        return any(word in text_lower for word in kinyarwanda_words)
