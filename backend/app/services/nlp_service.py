"""
NLP Service — handles query processing and legal knowledge base search.

Enhanced pipeline (v2):
  - Multi-domain dataset (criminal, civil, land, commercial, constitutional, GBV/family)
  - Hybrid semantic + TF-IDF retrieval via RetrievalEngine
  - Structured citations via CitationEngine
  - Law-case matching via LawCaseMatcher
  - Role-tailored responses (citizen / law_student / professional_lawyer)
  - OpenAI GPT fallback (optional, requires OPENAI_API_KEY)
"""
import os
import hashlib
import logging

from app.services.dataset_loader import DatasetLoader
from app.services.retrieval_engine import RetrievalEngine
from app.services.citation_engine import CitationEngine
from app.services.law_case_matcher import LawCaseMatcher

logger = logging.getLogger(__name__)

LEGAL_DISCLAIMER = "\n\n---\n*This information is for general guidance only and does not constitute certified legal advice. For your specific situation, please consult a qualified Rwandan lawyer.*"

OUT_OF_SCOPE_KEYWORDS = ['international', 'usa', 'uk', 'kenya', 'uganda', 'europe', 'america', 'france']

GREETINGS = {
    'hello', 'hi', 'hey', 'helo', 'hell', 'hii', 'howdy',
    'good morning', 'good afternoon', 'good evening', 'greetings',
    'sup', 'whats up', "what's up", 'yo'
}
GREETING_PREFIXES = ('hello', 'hi ', 'hey ', 'good morning', 'good afternoon', 'good evening')
INTRO_PREFIXES = ('i am ', "i'm ", 'my name is ', 'this is ', 'call me ')
THANKS_KEYWORDS = {'thank', 'thanks', 'thank you', 'merci', 'asante', 'appreciate'}
HELP_KEYWORDS = {'help', 'what can you do', 'how does this work', 'what do you know', 'what do you do'}

DOMAIN_LABELS = {
    'gbv': '🛡️ GBV & Family Law',
    'family': '👨‍👩‍👧 Family Law',
    'criminal': '⚖️ Criminal Law',
    'civil': '📋 Civil Law',
    'land': '🏠 Land Law',
    'commercial': '💼 Commercial Law',
    'constitutional': '📜 Constitutional Law',
}

ROLE_LABELS = {
    'citizen': '👤 Citizen',
    'law_student': '🎓 Law Student',
    'professional_lawyer': '⚖️ Legal Professional'
}


def _greeting_response(name: str = None) -> str:
    greeting = f"Hello{', ' + name.title() + '!' if name else '!'} 👋"
    return (
        f"{greeting} I'm your Rwanda Legal Assistant, here to help you understand Rwandan law.\n\n"
        "**I can help you with:**\n\n"
        "• 🛡️ **GBV & Family Law** — domestic violence, marriage, divorce, child custody\n"
        "• ⚖️ **Criminal Law** — offenses, penalties, rights of the accused\n"
        "• 📋 **Civil Law** — contracts, civil liability, compensation\n"
        "• 🏠 **Land Law** — land rights, registration, disputes, inheritance\n"
        "• 💼 **Commercial Law** — companies, business regulations, competition\n"
        "• 📜 **Constitutional Law** — fundamental rights, government structure\n\n"
        "**Try asking:**\n"
        "• What is the punishment for theft in Rwanda?\n"
        "• Can women inherit land in Rwanda?\n"
        "• What are the grounds for divorce?\n"
        "• What is the minimum age for marriage?\n\n"
        "Just type your question and I'll provide accurate legal information!"
    )


THANKS_RESPONSE = "You're welcome! Feel free to ask any other legal questions about Rwandan law."

HELP_RESPONSE = (
    "**I'm here to help you understand Rwandan law!** 🇷🇼\n\n"
    "**What I can do:**\n\n"
    "• 🛡️ **GBV & Family Law** — gender-based violence, marriage, divorce, child custody, inheritance\n"
    "• ⚖️ **Criminal Law** — murder, theft, assault, fraud, corruption, drug offenses, penalties\n"
    "• 📋 **Civil Law** — contracts, civil liability, compensation for damages\n"
    "• 🏠 **Land Law** — land ownership, registration, inheritance, expropriation, disputes\n"
    "• 💼 **Commercial Law** — company registration, director duties, shareholder rights\n"
    "• 📜 **Constitutional Law** — fundamental rights, freedom of expression, right to fair trial\n\n"
    "**How to ask:**\n"
    "• Be specific: 'What is the penalty for assault?' instead of 'Tell me about crime'\n"
    "• Ask one question at a time for the best results\n"
    "• Use simple, clear language\n\n"
    "Just type your question and I'll provide accurate legal information with citations!"
)


def _build_answer_for_role(item: dict, role: str, all_results: list = None) -> str:
    """Compose a role-tailored response."""
    role = role or 'citizen'
    all_results = all_results or [item]

    if role == 'citizen':
        parts = []
        simplified = item.get('simplified_answer', '')
        parts.append(simplified)

        prison = item.get('penalty_imprisonment')
        fine = item.get('penalty_fine_rwf')
        if prison or fine:
            penalty_parts = []
            if prison:
                penalty_parts.append(f"up to {prison} in prison")
            if fine:
                penalty_parts.append(f"a fine of {fine}")
            parts.append(f"\nIf someone does this, they can face {' and '.join(penalty_parts)}.")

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

    elif role == 'law_student':
        parts = []
        parts.append(f"**Overview**\n{item.get('simplified_answer', '')}")

        legal = item.get('legal_answer')
        if legal:
            parts.append(f"\n**Legal Provision**\n{legal}")

        ref = item.get('article_reference')
        if ref:
            parts.append(f"\n**Statutory Reference**\n{ref}")

        offense = item.get('offense_type')
        if offense:
            parts.append(f"\n**Offense Type:** {offense}")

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

        others = [r for r in all_results[1:] if r.get('article_reference') != ref]
        if others:
            related = "\n".join(
                f"• {r['article_reference']} — {r['simplified_answer'][:80]}..."
                for r in others[:2]
            )
            parts.append(f"\n**Related Provisions**\n{related}")

        return "\n".join(parts)

    else:  # professional_lawyer
        parts = []
        legal = item.get('legal_answer') or item.get('simplified_answer', '')
        parts.append(f"**Statutory Provision**\n{legal}")

        ref = item.get('article_reference')
        source = item.get('source_law')
        if ref:
            parts.append(f"\n**Citation:** {ref}" + (f" ({source})" if source else ""))

        offense = item.get('offense_type')
        category = item.get('category')
        if offense or category:
            cls_parts = []
            if category:
                cls_parts.append(f"Category: {category}")
            if offense:
                cls_parts.append(f"Offense: {offense}")
            parts.append("\n**Classification**\n" + " | ".join(cls_parts))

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
        self.dataset = DatasetLoader.load_all()
        self.judicial_decisions = DatasetLoader.load_judicial_decisions()
        
        # Validate dataset
        validation_report = DatasetLoader.validate(self.dataset)
        if validation_report['warning_count'] > 0:
            logger.warning(f"Dataset validation warnings: {validation_report['warning_count']}")
            for warning in validation_report['warnings'][:5]:
                logger.warning(f"  {warning}")
        
        self.retrieval_engine = RetrievalEngine(self.dataset)
        self.citation_engine = CitationEngine()
        self.law_case_matcher = LawCaseMatcher(self.judicial_decisions)
        self.openai_client = self._init_openai()
        
        quality_score = DatasetLoader.get_quality_score(self.dataset)
        logger.info(
            f"NLPService initialised: {len(self.dataset)} legal entries, "
            f"{len(self.judicial_decisions)} judicial decisions, "
            f"retrieval mode: {self.retrieval_engine.mode}, "
            f"data quality: {quality_score}%"
        )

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
        q = query.lower().strip().rstrip('!?.')
        if q in GREETINGS or any(q.startswith(p) for p in GREETING_PREFIXES):
            return ('greeting', None)
        for prefix in INTRO_PREFIXES:
            if q.startswith(prefix):
                name = query.strip()[len(prefix):].strip().split()[0].rstrip('.,!')
                return ('intro', name)
        if any(t in q for t in THANKS_KEYWORDS):
            return ('thanks', None)
        if any(h in q for h in HELP_KEYWORDS):
            return ('help', None)
        return ('legal', None)

    def search(self, query: str, top_k: int = 5) -> list:
        return self.retrieval_engine.search(query, top_k)

    def build_response(self, query: str, conversation_history: list = None, session_role: str = 'citizen') -> dict:
        role = session_role or 'citizen'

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
                'law_student': "This query falls outside the jurisdiction of Rwandan law. This system is limited to Rwandan statutory provisions.",
                'professional_lawyer': "Query out of scope. This system covers Rwandan domestic law exclusively. International or comparative law queries are not supported."
            }.get(role, "This query is outside the scope of Rwandan law.")
            return {'answer': msg, 'citations': [], 'source': 'scope_filter', 'fallback': False}

        results = self.search(query)

        # Check if results meet minimum quality threshold
        if not results or (results and results[0].get('score', 0) < 0.30):
            # Provide helpful suggestions based on query
            suggestions = self._get_helpful_suggestions(query, role)
            msg = {
                'citizen': f"I couldn't find a specific answer to that question. {suggestions}\n\nTry rephrasing your question or ask about a specific legal topic like marriage, divorce, land rights, or criminal offenses.",
                'law_student': f"No matching legal provision found for this query. {suggestions}\n\nConsider rephrasing with specific legal terms or consulting the Official Gazette directly.",
                'professional_lawyer': f"No responsive provision identified in the current knowledge base. {suggestions}\n\nQuery may require manual research in the Official Gazette or Rwanda Law Reform Commission publications."
            }.get(role, "No relevant legal provision found.")
            return {
                'answer': msg, 'citations': [], 'source': 'no_match', 'fallback': True,
                'domain': None, 'retrieval_source': 'no_match', 'cases': [], 'session_role': role, 'role_label': ROLE_LABELS.get(role)
            }

        # Try OpenAI enhanced response
        if self.openai_client and conversation_history is not None:
            try:
                return self._openai_response(query, results, conversation_history, role)
            except Exception as e:
                logger.warning(f"OpenAI fallback failed: {e}")

        best = results[0]
        domain = best.get('domain', 'gbv')
        retrieval_source = best.get('retrieval_source', 'tfidf')

        answer = _build_answer_for_role(best, role, all_results=results) + LEGAL_DISCLAIMER
        citations = self.citation_engine.format_citations(results)
        
        # Get cases for all results
        all_cases = []
        for result in results:
            cases_for_result = self.law_case_matcher.get_cases(result, role)
            all_cases.extend(cases_for_result)
        
        # Remove duplicates and limit to top 3
        seen_cases = set()
        unique_cases = []
        for case in all_cases:
            case_key = (case['case_name'], case['year'])
            if case_key not in seen_cases:
                seen_cases.add(case_key)
                unique_cases.append(case)
        cases = unique_cases[:3]

        return {
            'answer': answer,
            'legal_answer': best.get('legal_answer'),
            'citations': citations,
            'cases': cases,
            'source': 'local',
            'fallback': False,
            'domain': domain,
            'domain_label': DOMAIN_LABELS.get(domain, domain),
            'retrieval_source': retrieval_source,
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
            f"[{r.get('article_reference', '')}]\nQ: {r.get('user_question', '')}\nA: {r.get('simplified_answer', '')}\nLegal: {r.get('legal_answer', '')}"
            for r in results
        ])
        messages = [
            {
                "role": "system",
                "content": (
                    f"You are a legal information assistant for Rwandan law. {role_instruction} "
                    "Answer using only the provided legal context. Never provide certified legal advice. "
                    "Always end with a disclaimer that this is not certified legal advice."
                )
            }
        ]
        for turn in (history or [])[-5:]:
            messages.append({"role": turn['role'], "content": turn['content']})
        messages.append({
            "role": "user",
            "content": f"Legal context:\n{context}\n\nUser question: {query}"
        })

        response = self.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=600,
            temperature=0.2
        )
        answer = response.choices[0].message.content
        if LEGAL_DISCLAIMER.strip() not in answer:
            answer += LEGAL_DISCLAIMER

        best = results[0]
        citations = self.citation_engine.format_citations(results)
        
        # Get cases for all results
        all_cases = []
        for result in results:
            cases_for_result = self.law_case_matcher.get_cases(result, role)
            all_cases.extend(cases_for_result)
        
        # Remove duplicates and limit to top 3
        seen_cases = set()
        unique_cases = []
        for case in all_cases:
            case_key = (case['case_name'], case['year'])
            if case_key not in seen_cases:
                seen_cases.add(case_key)
                unique_cases.append(case)
        cases = unique_cases[:3]

        return {
            'answer': answer,
            'citations': citations,
            'cases': cases,
            'source': 'openai',
            'fallback': False,
            'domain': best.get('domain', 'gbv'),
            'domain_label': DOMAIN_LABELS.get(best.get('domain', 'gbv'), ''),
            'retrieval_source': best.get('retrieval_source', 'hybrid'),
            'session_role': role,
            'role_label': ROLE_LABELS.get(role, role)
        }

    @staticmethod
    def hash_query(query: str) -> str:
        return hashlib.sha256(query.encode()).hexdigest()
    
    def _get_helpful_suggestions(self, query: str, role: str) -> str:
        """Generate helpful suggestions based on the query."""
        q_lower = query.lower()
        
        # Detect topic and provide relevant suggestions
        if any(word in q_lower for word in ['marry', 'marriage', 'wedding', 'spouse', 'husband', 'wife']):
            return "I can help with marriage age requirements, prohibited relationships, or marriage types in Rwanda."
        elif any(word in q_lower for word in ['divorce', 'separation', 'split']):
            return "I can explain grounds for divorce, court procedures, or effects of divorce under Rwandan law."
        elif any(word in q_lower for word in ['land', 'property', 'inherit', 'estate']):
            return "I can help with land ownership, inheritance rights, or property registration in Rwanda."
        elif any(word in q_lower for word in ['violence', 'abuse', 'assault', 'gbv', 'domestic']):
            return "I can provide information about GBV laws, penalties, and victim protection in Rwanda."
        elif any(word in q_lower for word in ['child', 'custody', 'parent', 'guardian']):
            return "I can explain parental authority, child custody, or guardianship under Rwandan law."
        elif any(word in q_lower for word in ['crime', 'criminal', 'penalty', 'prison', 'jail']):
            return "I can help with criminal offenses, penalties, and legal procedures in Rwanda."
        else:
            return "I specialize in Rwandan law including family law, criminal law, land law, and GBV."


# Singleton instance
nlp_service = NLPService()
