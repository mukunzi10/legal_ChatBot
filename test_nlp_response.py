"""
Test script to debug the NLP service response issue.
"""
import sys
sys.path.insert(0, 'backend')

from app.services.nlp_service import nlp_service

# Test query that user reported
query = "Is gender-based violence a ground for divorce?"

print("Testing query:", query)
print("="*80)

result = nlp_service.build_response(query, conversation_history=None, session_role='citizen')

print("\nRESULT:")
print(f"Answer: {result['answer'][:200]}...")
print(f"\nCitations ({len(result.get('citations', []))}):")
for c in result.get('citations', []):
    print(f"  - {c.get('citation_text', c.get('article', 'N/A'))}")
print(f"\nDomain: {result.get('domain')}")
print(f"Domain Label: {result.get('domain_label')}")
print(f"Source: {result.get('source')}")
print(f"Fallback: {result.get('fallback')}")
print(f"Retrieval Source: {result.get('retrieval_source')}")
