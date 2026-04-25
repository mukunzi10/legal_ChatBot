"""
Citation Engine for formatting legal source references.
Implements Requirement 6: Citation and Source Referencing.
"""


class CitationEngine:
    """Formats citations for legal provisions."""
    
    @staticmethod
    def format_citations(results):
        """
        Format citations for a list of retrieved results.
        
        Args:
            results: List of dataset entries
            
        Returns:
            List of formatted citation objects (max 5)
        """
        if not results:
            return []
        
        citations = []
        for item in results[:5]:  # Max 5 citations per response
            citation = CitationEngine.format_single(item)
            if citation:
                citations.append(citation)
        
        return citations
    
    @staticmethod
    def format_single(item):
        if not item:
            return None

        law_name    = item.get('source_law', item.get('law_name', 'Rwandan Law'))
        article_num = item.get('article_number', '')
        article_ref = item.get('article_reference', f"Article {article_num}" if article_num else '')
        title       = item.get('title', '')
        pub_date    = item.get('publication_date', '')

        year = ''
        if pub_date:
            try:
                year = pub_date.split('-')[0]
            except Exception:
                year = pub_date

        # Format: "Law Name, Article N — Title (year)"
        citation_text = law_name
        if article_ref:
            citation_text += f", {article_ref}"
        if title:
            citation_text += f" — {title}"
        if year:
            citation_text += f" ({year})"

        verified = bool(item.get('source_url') or item.get('gazette_reference'))

        return {
            'id':               item.get('id', article_num),
            'article':          article_ref,
            'article_number':   article_num,
            'law':              law_name,
            'law_number':       item.get('law_number', ''),
            'title':            title,
            'publication_year': year,
            'citation_text':    citation_text,
            'verified':         verified,
        }
    
    @staticmethod
    def format_for_role(citations, role):
        """
        Adjust citation detail level based on user role.
        
        Args:
            citations: List of citation dicts
            role: User role (citizen, law_student, professional_lawyer)
            
        Returns:
            Formatted citations appropriate for role
        """
        if role == 'citizen':
            # Simplified citations for citizens
            return [{'text': c['citation_text']} for c in citations]
        else:
            # Full citations for students and lawyers
            return citations
