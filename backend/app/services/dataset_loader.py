"""
Dataset Loader with validation and quality scoring.
Implements Requirement 1: Expanded Multi-Domain Legal Dataset
and Requirement 10: Dataset Parser and Serializer.
"""
import json
import os
from datetime import datetime


class DatasetLoader:
    """Loads and validates legal datasets."""
    
    # Required fields per Requirement 1
    REQUIRED_FIELDS = [
        'id', 'domain', 'source_law', 'law_number', 'publication_date',
        'intent', 'user_question', 'simplified_answer', 'legal_answer',
        'article_reference', 'category', 'user_type'
    ]
    
    VALID_DOMAINS = [
        'gbv', 'family', 'criminal', 'civil', 'land', 'commercial', 'constitutional'
    ]
    
    VALID_USER_TYPES = ['citizen', 'law_student', 'legal_professional', 'all']
    
    @staticmethod
    def load_all(data_dir='app/data'):
        """
        Load all domain dataset files.
        
        Args:
            data_dir: Directory containing dataset JSON files
            
        Returns:
            Combined list of all dataset entries
        """
        dataset_files = [
            'gbv_family_law_dataset_v2.json',
            'criminal_law_dataset.json',
            'civil_law_dataset.json',
            'land_law_dataset.json',
            'commercial_law_dataset.json',
            'constitutional_law_dataset.json'
        ]
        
        all_entries = []
        
        for filename in dataset_files:
            filepath = os.path.join(data_dir, filename)
            if os.path.exists(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            all_entries.extend(data)
                            print(f"✓ Loaded {len(data)} entries from {filename}")
                        else:
                            print(f"⚠ Warning: {filename} does not contain a list")
                except Exception as e:
                    print(f"⚠ Warning: Could not load {filename}: {e}")
            else:
                print(f"⚠ Warning: {filename} not found")
        
        print(f"✓ Total entries loaded: {len(all_entries)}")
        return all_entries
    
    @staticmethod
    def load_judicial_decisions(data_dir='app/data'):
        """Load judicial decisions dataset."""
        filepath = os.path.join(data_dir, 'judicial_decisions.json')
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    print(f"✓ Loaded {len(data)} judicial decisions")
                    return data
            except Exception as e:
                print(f"⚠ Warning: Could not load judicial decisions: {e}")
        else:
            print(f"⚠ Warning: judicial_decisions.json not found")
        
        return []
    
    @staticmethod
    def validate(entries):
        """
        Validate dataset entries against schema.
        
        Args:
            entries: List of dataset entries
            
        Returns:
            Validation report dict
        """
        errors = []
        warnings = []
        
        for idx, entry in enumerate(entries):
            entry_id = entry.get('id', f'entry_{idx}')
            
            # Check required fields
            for field in DatasetLoader.REQUIRED_FIELDS:
                if field not in entry or not entry[field]:
                    errors.append(f"{entry_id}: Missing required field '{field}'")
            
            # Validate domain
            domain = entry.get('domain', '')
            if domain and domain not in DatasetLoader.VALID_DOMAINS:
                warnings.append(f"{entry_id}: Invalid domain '{domain}'")
            
            # Validate user_type
            user_type = entry.get('user_type', '')
            if user_type and user_type not in DatasetLoader.VALID_USER_TYPES:
                warnings.append(f"{entry_id}: Invalid user_type '{user_type}'")
            
            # Check superseded_by reference
            superseded_by = entry.get('superseded_by')
            if superseded_by:
                # Check if referenced entry exists
                if not any(e.get('id') == superseded_by for e in entries):
                    warnings.append(f"{entry_id}: superseded_by references non-existent ID '{superseded_by}'")
        
        return {
            'total_entries': len(entries),
            'errors': errors,
            'warnings': warnings,
            'error_count': len(errors),
            'warning_count': len(warnings),
            'valid': len(errors) == 0
        }
    
    @staticmethod
    def get_quality_score(entries):
        """
        Calculate data quality score (Requirement 1.8).
        
        Args:
            entries: List of dataset entries
            
        Returns:
            Quality score as percentage (0-100)
        """
        if not entries:
            return 0.0
        
        complete_count = 0
        
        for entry in entries:
            # Check if all required fields are populated
            is_complete = all(
                field in entry and entry[field] not in [None, '', []]
                for field in DatasetLoader.REQUIRED_FIELDS
            )
            
            if is_complete:
                complete_count += 1
        
        score = (complete_count / len(entries)) * 100
        return round(score, 2)
    
    @staticmethod
    def get_quality_audit(entries):
        """
        Generate detailed quality audit report (Requirement 1.9).
        
        Args:
            entries: List of dataset entries
            
        Returns:
            Audit report dict
        """
        if not entries:
            return {
                'total_entries': 0,
                'both_answers_populated': 0.0,
                'valid_article_reference': 0.0,
                'valid_user_type': 0.0
            }
        
        both_answers = 0
        valid_article = 0
        valid_user_type = 0
        
        for entry in entries:
            # Check both answers populated
            if entry.get('simplified_answer') and entry.get('legal_answer'):
                both_answers += 1
            
            # Check valid article reference
            if entry.get('article_reference') and (
                entry.get('source_url') or entry.get('gazette_reference')
            ):
                valid_article += 1
            
            # Check valid user_type
            if entry.get('user_type') in DatasetLoader.VALID_USER_TYPES:
                valid_user_type += 1
        
        total = len(entries)
        
        return {
            'total_entries': total,
            'both_answers_populated': round((both_answers / total) * 100, 2),
            'valid_article_reference': round((valid_article / total) * 100, 2),
            'valid_user_type': round((valid_user_type / total) * 100, 2),
            'overall_quality_score': DatasetLoader.get_quality_score(entries)
        }
    
    @staticmethod
    def save_dataset(entries, output_path):
        """
        Save dataset to JSON file (Dataset_Printer - Requirement 10).
        
        Args:
            entries: List of dataset entries
            output_path: Output file path
            
        Returns:
            Success boolean
        """
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(entries, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving dataset: {e}")
            return False
