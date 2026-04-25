"""
NLP Service — rebuilt to use trained models:
  articles.pkl + tfidf_vectorizer.pkl + tfidf_matrix.npz + embeddings_cache.pkl

Pipeline:
  1. Intent classification (greeting / help / thanks / legal)
  2. Hybrid retrieval (TF-IDF + semantic) over 271 trained law articles
  3. Role-tailored response (citizen / law_student / professional_lawyer)
  4. Citation formatting from retrieved articles
"""
import os
import random
import hashlib
import logging

from app.services.retrieval_engine import RetrievalEngine
from app.services.citation_engine import CitationEngine
from app.services.law_case_matcher import LawCaseMatcher
from app.services.dataset_loader import DatasetLoader

logger = logging.getLogger(__name__)

LEGAL_DISCLAIMER = (
    "\n\n---\n*This information is for general guidance only and does not constitute "
    "certified legal advice. For your specific situation, please consult a qualified Rwandan lawyer.*"
)

OUT_OF_SCOPE = ['international', 'usa', 'uk', 'kenya', 'uganda', 'europe', 'america', 'france']

GREETINGS = {
    'hello', 'hi', 'hey', 'helo', 'hii', 'howdy',
    'good morning', 'good afternoon', 'good evening', 'greetings',
    'sup', 'whats up', "what's up", 'yo', 'bonjour', 'muraho', 'salut'
}
GREETING_PREFIXES = ('hello', 'hi ', 'hey ', 'good morning', 'good afternoon', 'good evening')
INTRO_PREFIXES    = ('i am ', "i'm ", 'my name is ', 'this is ', 'call me ')
THANKS_KEYWORDS   = {'thank', 'thanks', 'thank you', 'merci', 'asante', 'appreciate', 'murakoze', 'grateful'}
HELP_KEYWORDS     = {'help', 'what can you do', 'how does this work', 'what do you know', 'what do you do'}
JOKE_KEYWORDS     = {'joke', 'funny', 'laugh', 'humor', 'humour', 'tell me a joke', 'make me laugh', 'fun fact'}
COMPLIMENT_KEYWORDS = {'you are great', 'you are good', 'you are amazing', 'well done', 'good job',
                       'nice', 'awesome', 'excellent', 'brilliant', 'smart', 'clever', 'impressive'}
FAREWELL_KEYWORDS = {'bye', 'goodbye', 'see you', 'later', 'farewell', 'ciao', 'au revoir', 'good night', 'goodnight'}
WELLBEING_KEYWORDS = {'how are you', 'how are you doing', 'how do you do', 'are you ok',
                      'how is it going', "how's it going"}
IDENTITY_KEYWORDS = {'who are you', 'what are you', 'are you a robot', 'are you human', 'are you ai',
                     'what is your name', "what's your name", 'who made you', 'who created you'}

DOMAIN_LABELS = {
    'gbv':            '🛡️ GBV & Family Law',
    'family':         '👨‍👩‍👧 Family Law',
    'criminal':       '⚖️ Criminal Law',
    'civil':          '📋 Civil Law',
    'land':           '🏠 Land Law',
    'commercial':     '💼 Commercial Law',
    'constitutional': '📜 Constitutional Law',
}

ROLE_LABELS = {
    'citizen':             '👤 Citizen',
    'law_student':         '🎓 Law Student',
    'professional_lawyer': '⚖️ Legal Professional',
}


# ── Response banks ────────────────────────────────────────────────────────────

LEGAL_JOKES = [
    "Why did the lawyer bring a ladder to court? 🪜\nBecause the case was going to a higher court! ⚖️",
    "What do you call a lawyer who doesn't chase ambulances?\nRetired! 😄",
    "Why did the judge go to school? 📚\nTo improve his *ruling*! ⚖️",
    "What's the difference between a good lawyer and a bad lawyer? 🤔\nA bad lawyer makes your case drag on for months. A good lawyer makes it drag on for years! 😅",
    "What do you call a smiling, courteous person at a bar association meeting?\nThe caterer! 😄",
    "Why did the law student fail the exam? 📝\nBecause he kept objecting to the questions! ⚖️",
    "What's a lawyer's favorite drink? ☕\nLegal-tea! 🍵",
    "How many lawyers does it take to change a light bulb? 💡\nThree — one to change it, one to argue it was already changed, and one to appeal the decision! 😂",
    "Why did the contract go to therapy? 📄\nBecause it had too many *clauses*! 😄",
    "What do lawyers wear to court? 👔\nLaw-suits! 😂",
]

GREETING_RESPONSES = [
    "Hello! 👋 Great to see you! I'm your Rwanda Legal Assistant. Ask me anything about Rwandan law — family, criminal, land, commercial, or constitutional law. How can I help you today?",
    "Hi there! 😊 Welcome to the Rwanda Legal Assistant. I'm here to help you understand Rwandan law in simple, clear language. What legal question can I answer for you?",
    "Hey! 👋 I'm your AI-powered legal guide for Rwanda. Whether it's about marriage, land rights, criminal penalties, or your constitutional rights — I've got you covered. What would you like to know?",
    "Muraho! 🇷🇼 Hello and welcome! I'm the Rwanda Legal Assistant. I can explain Rwandan laws in plain language. Feel free to ask your legal question!",
    "Greetings! ⚖️ I'm your Rwanda Legal Assistant, trained on Rwandan laws and regulations. Ask me about your rights, legal procedures, or any law-related question!",
]

THANKS_RESPONSES = [
    "You're very welcome! 😊 It's my pleasure to help. Feel free to ask any other legal questions about Rwandan law anytime!",
    "Happy to help! 🙏 If you have more legal questions, I'm always here. Don't hesitate to ask!",
    "Glad I could assist! ⚖️ Remember, for serious legal matters, always consult a qualified Rwandan lawyer. Is there anything else you'd like to know?",
    "Murakoze! 🇷🇼 (Thank you too!) It's great to be helpful. Ask me anything else about Rwandan law!",
    "My pleasure! 😊 That's what I'm here for. Legal information should be accessible to everyone. Any other questions?",
]

WELLBEING_RESPONSES = [
    "I'm doing great, thank you for asking! 😊 I'm an AI, so I don't have bad days — just legal questions to answer! How can I help you with Rwandan law today?",
    "All systems running perfectly! ⚡ Ready to help you navigate Rwandan law. What's your legal question?",
    "Fantastic, thanks! 🌟 I'm always ready to help with legal information. What would you like to know about Rwandan law?",
    "I'm excellent — powered by trained AI and ready to assist! 🤖 What legal question can I answer for you today?",
]

IDENTITY_RESPONSES = [
    "I'm the **Rwanda Legal Assistant** 🇷🇼⚖️ — an AI-powered chatbot trained on Rwandan laws and regulations.\n\nI was built to help citizens, law students, and legal professionals understand Rwandan law in simple, clear language.\n\nI'm not a human lawyer, but I can explain laws, rights, penalties, and legal procedures based on official Rwandan legal texts. For certified legal advice, always consult a qualified lawyer!",
    "Great question! I'm an **AI Legal Assistant** specifically trained on Rwandan law. 🤖⚖️\n\nMy knowledge comes from:\n• 📚 Official Rwandan laws and regulations\n• ⚖️ The Penal Code, Family Law, Land Law, and more\n• 🏛️ Constitutional provisions and judicial decisions\n\nI'm here to make legal information accessible to everyone in Rwanda!",
]

COMPLIMENT_RESPONSES = [
    "Thank you so much! 😊 That really means a lot. I'm always working to give you the most accurate legal information. Is there a legal question I can help you with?",
    "Aww, you're too kind! 🙏 I'm just doing my job — making Rwandan law accessible to everyone. What can I help you with today?",
    "Thank you! 🌟 I'm glad I'm being helpful. That's exactly what I was built for! Any other legal questions?",
]

FAREWELL_RESPONSES = [
    "Goodbye! 👋 It was great helping you. Come back anytime you have legal questions about Rwandan law. Take care! 🇷🇼",
    "See you later! 😊 Remember, I'm always here when you need legal information. Stay safe! ⚖️",
    "Farewell! 🙏 Don't hesitate to return if you have more legal questions. Murabeho! 🇷🇼",
    "Bye for now! 👋 I hope I was helpful. Come back anytime — legal questions are always welcome here! ⚖️",
]


# ── Response functions ────────────────────────────────────────────────────────

def _greeting_response(name: str = None) -> str:
    if name:
        return (
            f"Hello, {name.title()}! 👋 Welcome to the Rwanda Legal Assistant.\n\n"
            "I'm your AI-powered guide to Rwandan law. Ask me anything about:\n\n"
            "• 🛡️ **GBV & Family Law** — domestic violence, marriage, divorce, child custody\n"
            "• ⚖️ **Criminal Law** — offenses, penalties, rights of the accused\n"
            "• 📋 **Civil Law** — contracts, civil liability, domicile, persons\n"
            "• 🏠 **Land Law** — land rights, registration, disputes, inheritance\n"
            "• 💼 **Commercial Law** — companies, business regulations, competition\n"
            "• 📜 **Constitutional Law** — fundamental rights, government structure\n\n"
            f"What legal question can I help you with today, {name.title()}?"
        )
    return random.choice(GREETING_RESPONSES)


THANKS_RESPONSE = random.choice([
    "You're very welcome! 😊 Feel free to ask any other legal questions about Rwandan law anytime!",
    "Happy to help! 🙏 Don't hesitate to ask more questions!",
    "Glad I could assist! ⚖️ Is there anything else you'd like to know?",
])

HELP_RESPONSE = (
    "**I'm here to help you understand Rwandan law!** 🇷🇼\n\n"
    "**Powered by trained AI models** (85.71% accuracy, 94.93% Top-3 accuracy)\n\n"
    "**What I can do:**\n\n"
    "• 🛡️ **GBV & Family Law** — gender-based violence, marriage, divorce, child custody\n"
    "• ⚖️ **Criminal Law** — offenses, penalties, rights of the accused\n"
    "• 📋 **Civil Law** — contracts, domicile, civil liability, persons\n"
    "• 🏠 **Land Law** — land ownership, registration, inheritance, disputes\n"
    "• 💼 **Commercial Law** — company registration, director duties, shareholder rights\n"
    "• 📜 **Constitutional Law** — fundamental rights, freedom of expression\n\n"
    "**Tips for best results:**\n"
    "• Be specific: 'What is parental authority?' instead of 'Tell me about children'\n"
    "• Ask one question at a time\n"
    "• Use plain language — the AI understands natural questions\n\n"
    "Just type your question and I'll provide accurate legal information with article citations!"
)


# ── Role-tailored response builder ───────────────────────────────────────────

def _build_answer(results: list, role: str) -> str:
    """Build a role-tailored answer from retrieved articles."""
    if not results:
        return ""

    best = results[0]
    role = role or 'citizen'

    title       = best.get('title', '')
    description = best.get('description', best.get('simplified_answer', ''))
    article_ref = best.get('article_reference', '')
    law_name    = best.get('source_law', '')

    if role == 'citizen':
        parts = [description]
        if len(results) > 1:
            related = results[1:3]
            extras = [f"• {r.get('title', '')}: {r.get('description', '')[:100]}..." for r in related]
            if extras:
                parts.append("\n**Related provisions:**\n" + "\n".join(extras))
        return "\n".join(parts)

    elif role == 'law_student':
        parts = [f"**Overview**\n{description}"]
        if article_ref:
            parts.append(f"\n**Statutory Reference**\n{article_ref}" + (f" ({law_name})" if law_name else ""))
        others = results[1:3]
        if others:
            related = "\n".join(
                f"• {r['article_reference']} — {r.get('description', '')[:80]}..."
                for r in others
            )
            parts.append(f"\n**Related Provisions**\n{related}")
        return "\n".join(parts)

    else:  # professional_lawyer
        parts = [f"**Statutory Provision**\n{description}"]
        if article_ref:
            parts.append(f"\n**Citation:** {article_ref}" + (f" ({law_name})" if law_name else ""))
        if title:
            parts.append(f"\n**Subject:** {title}")
        others = results[1:]
        if others:
            cross = "\n".join(
                f"• [{r['article_reference']}] {r.get('description', '')[:120]}..."
                for r in others
            )
            parts.append(f"\n**Cross-References**\n{cross}")
        return "\n".join(parts)


# ── NLPService ────────────────────────────────────────────────────────────────

class NLPService:
    def __init__(self):
        # Load trained retrieval engine (articles.pkl + tfidf + embeddings)
        self.retrieval_engine = RetrievalEngine(mode='hybrid')

        # Citation engine
        self.citation_engine = CitationEngine()

        # Law-case matcher (uses judicial decisions if available)
        try:
            judicial = DatasetLoader.load_judicial_decisions()
        except Exception:
            judicial = []
        self.law_case_matcher = LawCaseMatcher(judicial)

        # Optional OpenAI
        self.openai_client = self._init_openai()

        logger.info(
            f"NLPService ready — articles={len(self.retrieval_engine.articles)}, "
            f"mode={self.retrieval_engine.mode}"
        )

    def _init_openai(self):
        key = os.getenv('OPENAI_API_KEY')
        if key:
            try:
                from openai import OpenAI
                return OpenAI(api_key=key)
            except Exception:
                pass
        return None

    # ── Intent classification ─────────────────────────────────────────────────

    def classify_intent(self, query: str) -> tuple:
        q = query.lower().strip().rstrip('!?.')
        # Greeting
        if q in GREETINGS or any(q.startswith(p) for p in GREETING_PREFIXES):
            return ('greeting', None)
        # Intro / name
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
        # Joke
        if any(j in q for j in JOKE_KEYWORDS):
            return ('joke', None)
        # Wellbeing
        if any(w in q for w in WELLBEING_KEYWORDS):
            return ('wellbeing', None)
        # Identity
        if any(i in q for i in IDENTITY_KEYWORDS):
            return ('identity', None)
        # Farewell
        if any(f in q for f in FAREWELL_KEYWORDS):
            return ('farewell', None)
        # Compliment
        if any(c in q for c in COMPLIMENT_KEYWORDS):
            return ('compliment', None)
        return ('legal', None)

    def is_out_of_scope(self, query: str) -> bool:
        q = query.lower()
        return any(kw in q for kw in OUT_OF_SCOPE)

    # ── Search ────────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = 5) -> list:
        return self.retrieval_engine.search(query, top_k)

    # ── Main response builder ─────────────────────────────────────────────────

    def build_response(self, query: str, conversation_history: list = None,
                       session_role: str = 'citizen') -> dict:
        role = session_role or 'citizen'

        # Intent routing
        intent, extra = self.classify_intent(query)
        base = {'citations': [], 'source': 'intent', 'fallback': False,
                'session_role': role, 'role_label': ROLE_LABELS.get(role)}
        if intent == 'greeting':
            return {**base, 'answer': _greeting_response()}
        if intent == 'intro':
            return {**base, 'answer': _greeting_response(extra)}
        if intent == 'thanks':
            return {**base, 'answer': random.choice(THANKS_RESPONSES)}
        if intent == 'help':
            return {**base, 'answer': HELP_RESPONSE}
        if intent == 'joke':
            joke = random.choice(LEGAL_JOKES)
            return {**base, 'answer': f"Here's a legal joke for you! 😄\n\n{joke}\n\nHope that made you smile! 😊 Now, if you have any *serious* legal questions about Rwandan law, I'm ready to help!"}
        if intent == 'wellbeing':
            return {**base, 'answer': random.choice(WELLBEING_RESPONSES)}
        if intent == 'identity':
            return {**base, 'answer': random.choice(IDENTITY_RESPONSES)}
        if intent == 'farewell':
            return {**base, 'answer': random.choice(FAREWELL_RESPONSES)}
        if intent == 'compliment':
            return {**base, 'answer': random.choice(COMPLIMENT_RESPONSES)}

        # Scope filter
        if self.is_out_of_scope(query):
            msg = {
                'citizen': "Sorry, I can only help with Rwandan law. For other countries, please consult an international legal expert.",
                'law_student': "This query falls outside Rwandan law jurisdiction. This system covers Rwandan statutory provisions only.",
                'professional_lawyer': "Query out of scope. This system covers Rwandan domestic law exclusively.",
            }.get(role, "This query is outside the scope of Rwandan law.")
            return {**base, 'answer': msg, 'source': 'scope_filter'}

        # Retrieve
        results = self.search(query)

        # No match
        if not results or results[0].get('score', 0) < 0.10:
            suggestion = self._suggest(query)
            msg = {
                'citizen': f"I couldn't find a specific answer to that question. {suggestion}\n\nTry rephrasing or ask about a specific legal topic.",
                'law_student': f"No matching legal provision found. {suggestion}\n\nConsider rephrasing with specific legal terms.",
                'professional_lawyer': f"No responsive provision identified. {suggestion}\n\nQuery may require manual research in the Official Gazette.",
            }.get(role, "No relevant legal provision found.")
            return {
                **base, 'answer': msg, 'source': 'no_match', 'fallback': True,
                'domain': None, 'retrieval_source': 'no_match', 'cases': [],
            }

        # OpenAI enhanced response
        if self.openai_client and conversation_history is not None:
            try:
                return self._openai_response(query, results, conversation_history, role)
            except Exception as e:
                logger.warning(f"OpenAI fallback failed: {e}")

        # Build answer
        best = results[0]
        domain = best.get('domain', 'civil')
        answer = _build_answer(results, role) + LEGAL_DISCLAIMER
        citations = self.citation_engine.format_citations(results)

        # Cases (law_student / professional_lawyer only)
        all_cases = []
        for r in results:
            all_cases.extend(self.law_case_matcher.get_cases(r, role))
        seen, unique_cases = set(), []
        for c in all_cases:
            key = (c['case_name'], c['year'])
            if key not in seen:
                seen.add(key)
                unique_cases.append(c)

        return {
            'answer':           answer,
            'legal_answer':     best.get('legal_answer'),
            'citations':        citations,
            'cases':            unique_cases[:3],
            'source':           'trained_model',
            'fallback':         False,
            'domain':           domain,
            'domain_label':     DOMAIN_LABELS.get(domain, domain),
            'retrieval_source': best.get('retrieval_source', 'hybrid'),
            'category':         best.get('category'),
            'severity':         best.get('severity'),
            'session_role':     role,
            'role_label':       ROLE_LABELS.get(role, role),
        }

    # ── OpenAI enhanced response ──────────────────────────────────────────────

    def _openai_response(self, query: str, results: list, history: list, role: str) -> dict:
        role_instruction = {
            'citizen': 'Use plain, simple language. Avoid legal jargon.',
            'law_student': 'Provide both a plain explanation and the formal legal provision with article references.',
            'professional_lawyer': 'Provide the full formal legal text, statutory references, and article numbers.',
        }.get(role, 'Use plain language.')

        context = "\n\n".join([
            f"[{r.get('article_reference', '')}] {r.get('title', '')}: {r.get('description', '')}"
            for r in results
        ])
        messages = [{
            "role": "system",
            "content": (
                f"You are a legal information assistant for Rwandan law. {role_instruction} "
                "Answer using only the provided legal context. Never provide certified legal advice. "
                "Always end with a disclaimer that this is not certified legal advice."
            )
        }]
        for turn in (history or [])[-5:]:
            messages.append({"role": turn['role'], "content": turn['content']})
        messages.append({
            "role": "user",
            "content": f"Legal context:\n{context}\n\nQuestion: {query}"
        })

        response = self.openai_client.chat.completions.create(
            model="gpt-3.5-turbo", messages=messages, max_tokens=600, temperature=0.2
        )
        answer = response.choices[0].message.content
        if LEGAL_DISCLAIMER.strip() not in answer:
            answer += LEGAL_DISCLAIMER

        best = results[0]
        citations = self.citation_engine.format_citations(results)
        return {
            'answer':           answer,
            'citations':        citations,
            'cases':            [],
            'source':           'openai',
            'fallback':         False,
            'domain':           best.get('domain', 'civil'),
            'domain_label':     DOMAIN_LABELS.get(best.get('domain', 'civil'), ''),
            'retrieval_source': 'hybrid',
            'session_role':     role,
            'role_label':       ROLE_LABELS.get(role, role),
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _suggest(self, query: str) -> str:
        q = query.lower()
        if any(w in q for w in ['marry', 'marriage', 'wedding', 'spouse']):
            return "I can help with marriage age, prohibited relationships, or marriage types."
        if any(w in q for w in ['divorce', 'separation']):
            return "I can explain grounds for divorce or court procedures."
        if any(w in q for w in ['land', 'property', 'inherit']):
            return "I can help with land ownership, inheritance, or property registration."
        if any(w in q for w in ['violence', 'abuse', 'gbv', 'domestic']):
            return "I can provide information about GBV laws and victim protection."
        if any(w in q for w in ['child', 'custody', 'parent', 'guardian']):
            return "I can explain parental authority, child custody, or guardianship."
        if any(w in q for w in ['crime', 'criminal', 'penalty', 'prison']):
            return "I can help with criminal offenses and penalties."
        return "I specialise in Rwandan law: family, criminal, land, commercial, and constitutional law."

    @staticmethod
    def hash_query(query: str) -> str:
        return hashlib.sha256(query.encode()).hexdigest()


# Singleton
nlp_service = NLPService()
