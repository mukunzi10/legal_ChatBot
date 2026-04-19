"""
Usability Evaluator using System Usability Scale (SUS).
Implements Requirement 7.9 and 7.10: Usability metrics and scoring.
"""
import json
import os
from datetime import datetime


class UsabilityEvaluator:
    """System Usability Scale (SUS) evaluation for UX assessment."""
    
    # Standard SUS questionnaire (10 items, 5-point Likert scale)
    SUS_QUESTIONS = [
        {
            'id': 1,
            'text': 'I think that I would like to use this system frequently',
            'positive': True
        },
        {
            'id': 2,
            'text': 'I found the system unnecessarily complex',
            'positive': False
        },
        {
            'id': 3,
            'text': 'I thought the system was easy to use',
            'positive': True
        },
        {
            'id': 4,
            'text': 'I think that I would need the support of a technical person to use this system',
            'positive': False
        },
        {
            'id': 5,
            'text': 'I found the various functions in this system were well integrated',
            'positive': True
        },
        {
            'id': 6,
            'text': 'I thought there was too much inconsistency in this system',
            'positive': False
        },
        {
            'id': 7,
            'text': 'I would imagine that most people would learn to use this system very quickly',
            'positive': True
        },
        {
            'id': 8,
            'text': 'I found the system very cumbersome to use',
            'positive': False
        },
        {
            'id': 9,
            'text': 'I felt very confident using the system',
            'positive': True
        },
        {
            'id': 10,
            'text': 'I needed to learn a lot of things before I could get going with this system',
            'positive': False
        }
    ]
    
    def __init__(self):
        self.results_dir = 'app/data/usability_results'
        os.makedirs(self.results_dir, exist_ok=True)
    
    def calculate_sus_score(self, responses):
        """
        Calculate SUS score from responses.
        
        Args:
            responses: List of 10 integers (1-5) corresponding to Likert scale
            
        Returns:
            SUS score (0-100)
        """
        if len(responses) != 10:
            raise ValueError("SUS requires exactly 10 responses")
        
        if not all(1 <= r <= 5 for r in responses):
            raise ValueError("All responses must be between 1 and 5")
        
        score = 0
        
        # Process odd-numbered items (positive statements)
        for i in [0, 2, 4, 6, 8]:  # Questions 1, 3, 5, 7, 9
            score += responses[i] - 1
        
        # Process even-numbered items (negative statements)
        for i in [1, 3, 5, 7, 9]:  # Questions 2, 4, 6, 8, 10
            score += 5 - responses[i]
        
        # Multiply by 2.5 to get score out of 100
        sus_score = score * 2.5
        
        return round(sus_score, 1)
    
    def interpret_score(self, score):
        """
        Interpret SUS score according to standard scale.
        
        Args:
            score: SUS score (0-100)
            
        Returns:
            Interpretation dict with grade and adjective
        """
        if score >= 80.3:
            return {'grade': 'A', 'adjective': 'Excellent', 'acceptable': True}
        elif score >= 68:
            return {'grade': 'B', 'adjective': 'Good', 'acceptable': True}
        elif score >= 51:
            return {'grade': 'C', 'adjective': 'OK', 'acceptable': True}
        elif score >= 38:
            return {'grade': 'D', 'adjective': 'Poor', 'acceptable': False}
        else:
            return {'grade': 'F', 'adjective': 'Awful', 'acceptable': False}
    
    def record_evaluation(self, user_id, role, responses, demographics=None):
        """
        Record SUS evaluation for a user.
        
        Args:
            user_id: User identifier
            role: User role (citizen, law_student, professional_lawyer)
            responses: List of 10 Likert scale responses (1-5)
            demographics: Optional dict with user demographics
            
        Returns:
            Evaluation result dict
        """
        score = self.calculate_sus_score(responses)
        interpretation = self.interpret_score(score)
        
        evaluation = {
            'user_id': user_id,
            'role': role,
            'responses': responses,
            'sus_score': score,
            'interpretation': interpretation,
            'demographics': demographics or {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Save individual evaluation
        filename = f'sus_{user_id}_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.json'
        filepath = os.path.join(self.results_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(evaluation, f, indent=2, ensure_ascii=False)
        
        return evaluation
    
    def get_report(self):
        """
        Generate usability report with scores per role.
        
        Returns:
            Report dict with overall and per-role statistics
        """
        evaluations = self._load_all_evaluations()
        
        if not evaluations:
            return {
                'total_evaluations': 0,
                'message': 'No usability evaluations recorded yet'
            }
        
        # Overall statistics
        all_scores = [e['sus_score'] for e in evaluations]
        overall_mean = sum(all_scores) / len(all_scores)
        overall_interpretation = self.interpret_score(overall_mean)
        
        # Per-role statistics
        role_stats = {}
        for role in ['citizen', 'law_student', 'professional_lawyer']:
            role_evals = [e for e in evaluations if e['role'] == role]
            if role_evals:
                role_scores = [e['sus_score'] for e in role_evals]
                role_mean = sum(role_scores) / len(role_scores)
                role_stats[role] = {
                    'count': len(role_evals),
                    'mean_score': round(role_mean, 1),
                    'min_score': min(role_scores),
                    'max_score': max(role_scores),
                    'interpretation': self.interpret_score(role_mean),
                    'meets_target': role_mean >= 70  # Req 7.9 target
                }
            else:
                role_stats[role] = {
                    'count': 0,
                    'mean_score': None,
                    'message': 'No evaluations for this role'
                }
        
        # Check if target is met (Req 7.9: SUS ≥ 70)
        target_met = overall_mean >= 70
        
        report = {
            'total_evaluations': len(evaluations),
            'overall': {
                'mean_score': round(overall_mean, 1),
                'interpretation': overall_interpretation,
                'target_score': 70,
                'target_met': target_met,
                'min_users_required': 10,
                'min_users_met': len(evaluations) >= 10
            },
            'by_role': role_stats,
            'generated_at': datetime.utcnow().isoformat()
        }
        
        # Save report
        report_path = os.path.join(self.results_dir, 'usability_report.json')
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        return report
    
    def _load_all_evaluations(self):
        """Load all recorded evaluations."""
        evaluations = []
        
        if not os.path.exists(self.results_dir):
            return evaluations
        
        for filename in os.listdir(self.results_dir):
            if filename.startswith('sus_') and filename.endswith('.json'):
                filepath = os.path.join(self.results_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        evaluation = json.load(f)
                        evaluations.append(evaluation)
                except:
                    pass
        
        return evaluations
    
    def get_questionnaire(self):
        """Get the SUS questionnaire for frontend display."""
        return {
            'title': 'System Usability Scale (SUS)',
            'instructions': 'Please rate your agreement with each statement on a scale of 1 (Strongly Disagree) to 5 (Strongly Agree).',
            'scale': [
                {'value': 1, 'label': 'Strongly Disagree'},
                {'value': 2, 'label': 'Disagree'},
                {'value': 3, 'label': 'Neutral'},
                {'value': 4, 'label': 'Agree'},
                {'value': 5, 'label': 'Strongly Agree'}
            ],
            'questions': self.SUS_QUESTIONS
        }
