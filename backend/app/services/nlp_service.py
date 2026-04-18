"""
NLP Service — handles query processing and legal knowledge base search.
Primary: TF-IDF semantic similarity over the dataset.
Fallback: keyword search if primary fails.
Optional: OpenAI GPT for enhanced responses if API key is configured.
"""
import json
import os
import hashlib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATASET_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'gbv_family_law_dataset_v2.json')

LEGAL_DISCLAIMER = ""

OUT_OF_SCOPE_KEYWORDS = ['international', 'usa', 'uk', 'kenya', 'uganda', 'europe', 'america', 'france']

# Greetings and small talk — handle before legal search
GREETINGS = {
    'hello', 'hi', 'hey', 'helo', 'hell', 'hii', 'howdy',
    'good morning', 'good afternoon', 'good evening', 'greetings',
    'sup', 'whats up', "what's up", 'yo'
}

GREETING_PREFIXES = ('hello', 'hi ', 'hey ', 'good morning', 'good afternoon', 'good evening')

INTRO_PREFIXES = ('i am ', 'i\'m ', 'my name is ', 'this is ', 'call me ')

THANKS_KEYWORDS = {'thank', 'thanks', 'thank you', 'merci', 'asante', 'appreciate'}
HELP_KEYWORDS   = {'help', 'what can you do', 'how does this work', 'what do you know', 'what do you do'}

def _greeting_response(name: str = None) -> str:
    greeting = f"Hello{', ' + name.title() + '!' if name else '!'} 👋"
    return (
        f"{greeting} I'm the Rwanda Legal Assistant. I can help you understand Rwandan law "
        "on topics like gender-based violence, family law, marriage, divorce, and legal rights.\n\n"
        "Try asking me something like:\n"
        "• What is the punishment for rape in Rwanda?\n"
        "• What are my rights as a GBV victim?\n"
        "• Is polygamy legal in Rwanda?"
    )

THANKS_RESPONSE = "You're welcome! Feel free to ask any other legal questions."

HELP_RESPONSE = (
    "I can answer questions about Rwandan law, including:\n"
    "• Gender-based violence (GBV) laws\n"
    "• Family law — marriage, divorce, custody\n"
    "• Penalties for offenses like rape, adultery, polygamy\n"
    "• Legal rights of victims\n"
    "• Legal procedures and reporting\n\n"
    "Just type your question and I'll do my best to help!"
)
ROLE_LABELS = {
    'citizen': '👤 Citizen',
    'law_student': '🎓 Law Student',
    'professional_lawyer': '⚖️ Legal Professional'
}

def _build_answer_for_role(item: dict, role: str, all_results: list = None) -> str:
    """
    Compose a natural, intelligent response tailored to the user's role.
    Each role gets a completely different tone, depth, and structure.
    """
    role = role or 'citizen'
    all_results = all_results or [item]

    # ── CITIZEN ──────────────────────────────────────────────────────────────
    # Plain, warm, conversational. No jargon. Focus on what it means for them.
    if role == 'citizen':
        parts = []

        # Lead with the simplified answer in plain language
        simplified = item.get('simplified_answer', '')
        parts.append(simplified)

        # If there's a penalty, explain it in human terms
        prison = item.get('penalty_imprisonment')
        fine = item.get('penalty_fine_rwf')
        if prison or fine:
            penalty_parts = []
            if prison:
                penalty_parts.append(f"up to {prison} in prison")
            if fine:
                penalty_parts.append(f"a fine of {fine}")
            parts.append(f"\nIf someone does this, they can face {' and '.join(penalty_parts)}.")

        # Severity in plain terms
        severity = item.get('severity', '')
        severity_map = {
            'Very High': "This is considered a very serious crime in Rwanda.",
            'High': "This is treated as a serious offense under Rwandan law.",
            'Medium': "This offense carries a moderate penalty.",
            'Low-Medium': "This is a minor to moderate offense.",
        }
        if severity in severity_map:
            parts.append(severity_map[severity])

        return "\n".join(parts)

    # ── LAW STUDENT ──────────────────────────────────────────────────────────
    # Academic tone. Plain explanation first, then legal provision, article,
    # comparative notes if multiple results available.
    elif role == 'law_student':
        parts = []

        # Overview
        parts.append(f"**Overview**\n{item.get('simplified_answer', '')}")

        # Legal provision
        legal = item.get('legal_answer')
        if legal:
            parts.append(f"\n**Legal Provision**\n{legal}")

        # Statutory reference
        ref = item.get('article_reference')
        if ref:
            parts.append(f"\n**Statutory Reference**\n{ref}")

        # Offense classification
        offense = item.get('offense_type')
        if offense:
            parts.append(f"\n**Offense Type:** {offense}")

        # Penalty breakdown
        prison = item.get('penalty_imprisonment')
        fine = item.get('penalty_fine_rwf')
        severity = item.get('severity')
        if prison or fine or severity:
            penalty_lines = []
            if prison:
                penalty_lines.append(f"Imprisonment: {prison}")
            if fine:
                penalty_lines.append(f"Fine: {fine}")
            if severity:
                penalty_lines.append(f"Severity: {severity}")
            parts.append("\n**Penalty**\n" + "\n".join(penalty_lines))

        # Related provisions from other results
        others = [r for r in all_results[1:] if r.get('article_reference') != ref]
        if others:
            related = "\n".join(
                f"• {r['article_reference']} — {r['simplified_answer'][:80]}..."
                for r in others[:2]
            )
            parts.append(f"\n**Related Provisions**\n{related}")

        return "\n".join(parts)

    # ── PROFESSIONAL LAWYER ──────────────────────────────────────────────────
    # Formal, precise, complete. Full statutory text, all fields, cross-refs.
    else:
        parts = []

        # Formal legal answer as primary
        legal = item.get('legal_answer') or item.get('simplified_answer', '')
        parts.append(f"**Statutory Provision**\n{legal}")

        # Full reference
        ref = item.get('article_reference')
        source = item.get('source_law')
        if ref:
            parts.append(f"\n**Citation:** {ref}" + (f" ({source})" if source else ""))

        # Classification
        offense = item.get('offense_type')
        category = item.get('category')
        if offense or category:
            cls_parts = []
            if category:
                cls_parts.append(f"Category: {category}")
            if offense:
                cls_parts.append(f"Offense: {offense}")
            parts.append("\n**Classification**\n" + " | ".join(cls_parts))

        # Full penalty
        prison = item.get('penalty_imprisonment')
        fine = item.get('penalty_fine_rwf')
        severity = item.get('severity')
        if prison or fine or severity:
            pen = []
            if prison:
                pen.append(f"Imprisonment: {prison}")
            if fine:
                pen.append(f"Fine (RWF): {fine}")
            if severity:
                pen.append(f"Severity Rating: {severity}")
            parts.append("\n**Penalty & Severity**\n" + "\n".join(pen))

        # All related provisions
        others = [r for r in all_results[1:]]
        if others:
            cross = "\n".join(
                f"• [{r['article_reference']}] {r.get('legal_answer') or r['simplified_answer']}"
                for r in others
            )
            parts.append(f"\n**Cross-References**\n{cross}")

        return "\n".join(parts)


class NLPService:
    def __init__(self):
        self.dataset = self._load_dataset()
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        self._corpus = [f"{item['user_question']} {item['simplified_answer']}" for item in self.dataset]
        self.tfidf_matrix = self.vectorizer.fit_transform(self._corpus)
        self.openai_client = self._init_openai()

    def _load_dataset(self):
        with open(DATASET_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _init_openai(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if api_key:
            try:
                from openai import OpenAI
                return OpenAI(api_key=api_key)
            except Exception:
                return None
        return None

    def is_out_of_scope(self, query: str) -> bool:
        q = query.lower()
        return any(kw in q for kw in OUT_OF_SCOPE_KEYWORDS)

    def classify_intent(self, query: str) -> tuple:
        """
        Detect non-legal intents.
        Returns (intent, extra) where extra carries extracted data (e.g. name).
        """
        q = query.lower().strip().rstrip('!?.')

        # Greeting
        if q in GREETINGS or any(q.startswith(p) for p in GREETING_PREFIXES):
            return ('greeting', None)

        # Self-introduction: "I am Aline", "My name is John", "I'm Alice"
        for prefix in INTRO_PREFIXES:
            if q.startswith(prefix):
                name = query.strip()[len(prefix):].strip().split()[0].rstrip('.,!')
                return ('intro', name)

        # Thanks
        if any(t in q for t in THANKS_KEYWORDS):
            return ('thanks', None)

        # Help
        if any(h in q for h in HELP_KEYWORDS):
            return ('help', None)

        return ('legal', None)

    def search(self, query: str, top_k: int = 3) -> list:
        """TF-IDF semantic search — returns top_k matching entries."""
        try:
            query_vec = self.vectorizer.transform([query])
            scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
            top_indices = scores.argsort()[-top_k:][::-1]
            results = []
            for idx in top_indices:
                if scores[idx] > 0.05:  # minimum relevance threshold
                    results.append({**self.dataset[idx], 'score': float(scores[idx])})
            return results
        except Exception:
            return self._keyword_fallback(query, top_k)

    def _keyword_fallback(self, query: str, top_k: int = 3) -> list:
        """Simple keyword fallback when TF-IDF fails."""
        words = set(query.lower().split())
        scored = []
        for item in self.dataset:
            text = f"{item['user_question']} {item['simplified_answer']}".lower()
            score = sum(1 for w in words if w in text)
            if score > 0:
                scored.append({**item, 'score': score})
        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[:top_k]

    def build_response(self, query: str, conversation_history: list = None, session_role: str = 'citizen') -> dict:
        """Main entry point — returns structured chatbot response."""
        role = session_role or 'citizen'

        # ── Intent classification ─────────────────────────────────────────
        intent, extra = self.classify_intent(query)
        if intent == 'greeting':
            return {'answer': _greeting_response(), 'citations': [], 'source': 'intent', 'fallback': False, 'session_role': role, 'role_label': ROLE_LABELS.get(role)}
        if intent == 'intro':
            return {'answer': _greeting_response(extra), 'citations': [], 'source': 'intent', 'fallback': False, 'session_role': role, 'role_label': ROLE_LABELS.get(role)}
        if intent == 'thanks':
            return {'answer': THANKS_RESPONSE, 'citations': [], 'source': 'intent', 'fallback': False, 'session_role': role, 'role_label': ROLE_LABELS.get(role)}
        if intent == 'help':
            return {'answer': HELP_RESPONSE, 'citations': [], 'source': 'intent', 'fallback': False, 'session_role': role, 'role_label': ROLE_LABELS.get(role)}

        if self.is_out_of_scope(query):
            msg = {
                'citizen': "Sorry, I can only help with Rwandan law. For questions about other countries, please speak to an international legal expert.",
                'law_student': "This query falls outside the jurisdiction of Rwandan law. This system is limited to Rwandan statutory provisions. Please consult international law resources for cross-border matters.",
                'professional_lawyer': "Query out of scope. This system covers Rwandan domestic law exclusively (Law 59/2008 and related statutes). International or comparative law queries are not supported."
            }.get(role, "This query is outside the scope of Rwandan law.")
            return {'answer': msg, 'citations': [], 'source': 'scope_filter', 'fallback': False}

        results = self.search(query)

        if not results:
            msg = {
                'citizen': "I couldn't find an answer to that in my knowledge base. Try asking in different words, or speak to a legal professional for help.",
                'law_student': "No matching legal provision found for this query. Consider rephrasing or consulting the Official Gazette directly.",
                'professional_lawyer': "No responsive provision identified in the current knowledge base. Query may require manual research in the Official Gazette or Rwanda Law Reform Commission publications."
            }.get(role, "No relevant legal provision found.")
            return {'answer': msg, 'citations': [], 'source': 'no_match', 'fallback': True}

        # Try OpenAI enhanced response
        if self.openai_client and conversation_history is not None:
            try:
                return self._openai_response(query, results, conversation_history, role)
            except Exception:
                pass

        # Local response tailored to role
        best = results[0]
        answer = _build_answer_for_role(best, role, all_results=results) + LEGAL_DISCLAIMER
        citations = [
            {'id': r['id'], 'article': r['article_reference'], 'law': r['source_law']}
            for r in results
        ]
        return {
            'answer': answer,
            'legal_answer': best.get('legal_answer'),
            'citations': citations,
            'source': 'local',
            'fallback': False,
            'category': best.get('category'),
            'severity': best.get('severity'),
            'session_role': role,
            'role_label': ROLE_LABELS.get(role, role)
        }

    def _openai_response(self, query: str, results: list, history: list, role: str = 'citizen') -> dict:
        role_instruction = {
            'citizen': 'Use plain, simple language. Avoid legal jargon. Explain as if to a non-lawyer.',
            'law_student': 'Provide both a plain explanation and the formal legal provision with article references.',
            'professional_lawyer': 'Provide the full formal legal text, statutory references, offense classification, penalties, and severity.'
        }.get(role, 'Use plain language.')

        context = "\n\n".join([
            f"[{r['article_reference']}]\nQ: {r['user_question']}\nA: {r['simplified_answer']}\nLegal: {r.get('legal_answer','')}"
            for r in results
        ])
        messages = [
            {
                "role": "system",
                "content": (
                    f"You are a legal information assistant for Rwandan law. {role_instruction} "
                    "Answer using only the provided legal context. Never provide certified legal advice."
                )
            }
        ]
        for turn in history[-5:]:
            messages.append({"role": turn['role'], "content": turn['content']})
        messages.append({
            "role": "user",
            "content": f"Legal context:\n{context}\n\nUser question: {query}"
        })

        response = self.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=500,
            temperature=0.2
        )
        answer = response.choices[0].message.content + LEGAL_DISCLAIMER
        citations = [
            {'id': r['id'], 'article': r['article_reference'], 'law': r['source_law']}
            for r in results
        ]
        return {
            'answer': answer,
            'citations': citations,
            'source': 'openai',
            'fallback': False,
            'session_role': role,
            'role_label': ROLE_LABELS.get(role, role)
        }

    @staticmethod
    def hash_query(query: str) -> str:
        return hashlib.sha256(query.encode()).hexdigest()


# Singleton instance
nlp_service = NLPService()
