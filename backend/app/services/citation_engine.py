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
        """
        Format a single citation.
        
        Args:
            item: Dataset entry dict
            
        Returns:
            Citation dict with formatted reference
        """
        if not item:
            return None
        
        # Extract citation components
        law_name = item.get('source_law', 'Unknown Law')
        law_number = item.get('law_number', '')
        article = item.get('article_reference', '')
        pub_date = item.get('publication_date', '')
        
        # Extract year from publication date
        year = ''
        if pub_date:
            try:
                year = pub_date.split('-')[0]
            except:
                year = pub_date
        
        # Format citation: "Law Name No. X/YYYY, Article N (YYYY)"
        citation_text = law_name
        if law_number:
            citation_text += f" {law_number}"
        if article:
            citation_text += f", Article {article}"
        if year:
            citation_text += f" ({year})"
        
        # Check if verified (has source_url or gazette_reference)
        verified = bool(item.get('source_url') or item.get('gazette_reference'))
        
        return {
            'id': item.get('id', ''),
            'article': article,
            'law': law_name,
            'law_number': law_number,
            'publication_year': year,
            'citation_text': citation_text,
            'verified': verified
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
