"""
Baseline Evaluator for comparing TF-IDF and semantic search.
Implements Requirement 0: Baseline Comparison and Access Challenge Analysis.
"""
import json
import time
import os
from datetime import datetime


class BaselineEvaluator:
    """Evaluates and compares retrieval methods."""
    
    def __init__(self, retrieval_engine, dataset):
        """
        Initialize evaluator.
        
        Args:
            retrieval_engine: RetrievalEngine instance
            dataset: Full legal dataset
        """
        self.retrieval_engine = retrieval_engine
        self.dataset = dataset
    
    def run(self, eval_set_path='app/data/evaluation_set.json'):
        """
        Run baseline comparison evaluation.
        
        Args:
            eval_set_path: Path to evaluation set JSON
            
        Returns:
            Comparison report dict
        """
        # Load evaluation set
        try:
            with open(eval_set_path, 'r', encoding='utf-8') as f:
                eval_set = json.load(f)
        except FileNotFoundError:
            return {
                'error': f'Evaluation set not found at {eval_set_path}',
                'success': False
            }
        
        if len(eval_set) < 50:
            return {
                'error': f'Evaluation set must contain at least 50 entries (found {len(eval_set)})',
                'success': False
            }
        
        # Evaluate TF-IDF
        print("Evaluating TF-IDF baseline...")
        tfidf_metrics = self._evaluate_mode('tfidf', eval_set)
        
        # Evaluate Semantic
        print("Evaluating semantic search...")
        semantic_metrics = self._evaluate_mode('semantic', eval_set)
        
        # Compute deltas
        delta = {
            'mrr': semantic_metrics['mrr'] - tfidf_metrics['mrr'],
            'recall_at_5': semantic_metrics['recall_at_5'] - tfidf_metrics['recall_at_5'],
            'latency_ms': semantic_metrics['latency_ms'] - tfidf_metrics['latency_ms'],
            'no_match_rate': semantic_metrics['no_match_rate'] - tfidf_metrics['no_match_rate']
        }
        
        # Check for improvement
        improvement_flag = ''
        if delta['mrr'] <= 0 and delta['recall_at_5'] <= 0:
            improvement_flag = 'WARNING: Enhanced retrieval did not achieve measurable improvement. Review embedding model selection.'
        
        # Build report
        report = {
            'success': True,
            'evaluation_date': datetime.utcnow().isoformat(),
            'eval_set_size': len(eval_set),
            'tfidf_baseline': tfidf_metrics,
            'semantic_enhanced': semantic_metrics,
            'delta': delta,
            'improvement_flag': improvement_flag,
            'limitations_documented': {
                'vocabulary_mismatch': 'TF-IDF relies on exact keyword matching',
                'single_domain_coverage': 'Original system covered only GBV and family law',
                'no_multi_turn_context': 'TF-IDF does not maintain conversation context',
                'no_role_tailoring': 'TF-IDF provides same response regardless of user role'
            }
        }
        
        return report
    
    def _evaluate_mode(self, mode, eval_set):
        """
        Evaluate a specific retrieval mode.
        
        Args:
            mode: 'tfidf' or 'semantic'
            eval_set: List of evaluation queries
            
        Returns:
            Metrics dict
        """
        # Set mode
        original_mode = self.retrieval_engine.mode
        self.retrieval_engine.set_mode(mode)
        
        reciprocal_ranks = []
        recall_at_5_scores = []
        latencies = []
        no_match_count = 0
        
        for item in eval_set:
            query = item.get('query', '')
            expected_id = item.get('expected_id', '')
            
            # Measure latency
            start_time = time.time()
            results = self.retrieval_engine.search(query, top_k=5)
            latency_ms = (time.time() - start_time) * 1000
            latencies.append(latency_ms)
            
            # Check for no match
            if not results:
                no_match_count += 1
                reciprocal_ranks.append(0.0)
                recall_at_5_scores.append(0.0)
                continue
            
            # Compute MRR
            rank = None
            for idx, result in enumerate(results):
                if result.get('id') == expected_id:
                    rank = idx + 1
                    break
            
            if rank:
                reciprocal_ranks.append(1.0 / rank)
                recall_at_5_scores.append(1.0)
            else:
                reciprocal_ranks.append(0.0)
                recall_at_5_scores.append(0.0)
        
        # Compute metrics
        mrr = sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0
        recall_at_5 = sum(recall_at_5_scores) / len(recall_at_5_scores) if recall_at_5_scores else 0.0
        avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
        no_match_rate = no_match_count / len(eval_set) if eval_set else 0.0
        
        # Restore original mode
        self.retrieval_engine.set_mode(original_mode)
        
        return {
            'mrr': round(mrr, 4),
            'recall_at_5': round(recall_at_5, 4),
            'latency_ms': round(avg_latency, 2),
            'no_match_rate': round(no_match_rate, 4)
        }
    
    def save_report(self, report, output_path='app/data/evaluation_report.json'):
        """Save evaluation report to file with versioning."""
        try:
            # Save current report
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            # Save versioned copy for longitudinal tracking (Req 0.4)
            self._save_versioned_report(report)
            
            return True
        except Exception as e:
            print(f"Error saving report: {e}")
            return False
    
    def _save_versioned_report(self, report):
        """Save versioned evaluation report for longitudinal tracking."""
        log_dir = 'app/data/evaluation_logs'
        os.makedirs(log_dir, exist_ok=True)
        
        # Create timestamped filename
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f'evaluation_{timestamp}.json'
        filepath = os.path.join(log_dir, filename)
        
        # Add deployment metadata
        versioned_report = {
            **report,
            'deployment_date': datetime.utcnow().isoformat(),
            'version': timestamp,
            'retrieval_mode': self.retrieval_engine.mode
        }
        
        # Save versioned report
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(versioned_report, f, indent=2, ensure_ascii=False)
        
        # Also save as latest for quick access
        latest_path = os.path.join(log_dir, 'latest.json')
        with open(latest_path, 'w', encoding='utf-8') as f:
            json.dump(versioned_report, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Versioned evaluation saved: {filepath}")
    
    def get_evaluation_history(self):
        """Get historical evaluation reports for longitudinal analysis."""
        log_dir = 'app/data/evaluation_logs'
        if not os.path.exists(log_dir):
            return []
        
        history = []
        for filename in sorted(os.listdir(log_dir)):
            if filename.startswith('evaluation_') and filename.endswith('.json'):
                filepath = os.path.join(log_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        report = json.load(f)
                        history.append({
                            'version': report.get('version'),
                            'date': report.get('evaluation_date'),
                            'mrr_tfidf': report.get('tfidf_baseline', {}).get('mrr'),
                            'mrr_semantic': report.get('semantic_enhanced', {}).get('mrr'),
                            'improvement': report.get('delta', {}).get('mrr')
                        })
                except:
                    pass
        
        return history
