"""
Law-Case Matcher for linking statutory provisions to judicial decisions.
Implements Requirement 3: Law-Case Matching.
"""


class LawCaseMatcher:
    """Links legal provisions to relevant judicial decisions."""
    
    def __init__(self, judicial_decisions):
        """
        Initialize with judicial decisions dataset.
        
        Args:
            judicial_decisions: List of case entries
        """
        self.cases = judicial_decisions or []
        
        # Build index: provision_id -> list of cases
        self.provision_to_cases = {}
        for case in self.cases:
            related_ids = case.get('related_provision_ids', [])
            for prov_id in related_ids:
                if prov_id not in self.provision_to_cases:
                    self.provision_to_cases[prov_id] = []
                self.provision_to_cases[prov_id].append(case)
    
    def get_cases(self, provision, role):
        """
        Get linked judicial decisions for a provision.
        
        Args:
            provision: Dataset entry dict
            role: User role (citizen, law_student, professional_lawyer)
            
        Returns:
            List of case dicts (empty for citizen role)
        """
        # Citizens don't see cases (Req 3.3)
        if role == 'citizen':
            return []
        
        # Get provision ID
        prov_id = provision.get('id')
        if not prov_id:
            return []
        
        # Find linked cases
        cases = self.provision_to_cases.get(prov_id, [])
        
        # Rank by parent provision's score and return top 3
        provision_score = provision.get('score', 0.0)
        ranked_cases = []
        for case in cases:
            case_data = {
                'case_name': case.get('case_name', ''),
                'court': case.get('court', ''),
                'year': case.get('year', ''),
                'holding': case.get('holding', ''),
                'relevance_score': provision_score
            }
            ranked_cases.append(case_data)
        
        # Sort by relevance and return top 3
        ranked_cases.sort(key=lambda x: x['relevance_score'], reverse=True)
        return ranked_cases[:3]
    
    def get_cases_for_results(self, results, role):
        """
        Get cases for multiple provisions.
        
        Args:
            results: List of retrieved provisions
            role: User role
            
        Returns:
            Dict mapping provision IDs to case lists
        """
        cases_map = {}
        for provision in results:
            prov_id = provision.get('id')
            if prov_id:
                cases = self.get_cases(provision, role)
                if cases:
                    cases_map[prov_id] = cases
        
        return cases_map
