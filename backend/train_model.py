"""
Model Training Script for Rwandan Legal AI System
Trains a sentence-transformer model on legal dataset with intent classification
Evaluates with Accuracy, Precision, Recall, F1-Score
Uses 80/20 train/test split
"""

import json
import os
import pickle
import numpy as np
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader
import torch

# Import dataset loader
import sys
sys.path.insert(0, os.path.dirname(__file__))
from app.services.dataset_loader import DatasetLoader


class LegalModelTrainer:
    """Trains and evaluates legal text classification model."""
    
    def __init__(self, model_name='all-MiniLM-L6-v2', output_dir='app/models/trained'):
        """
        Initialize trainer.
        
        Args:
            model_name: Pre-trained model to use
            output_dir: Directory to save trained model
        """
        self.model_name = model_name
        self.output_dir = output_dir
        self.model = None
        self.dataset = None
        self.train_data = None
        self.test_data = None
        self.intent_to_id = {}
        self.id_to_intent = {}
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        print("="*80)
        print("RWANDAN LEGAL AI - MODEL TRAINING")
        print("="*80)
        print(f"Model: {model_name}")
        print(f"Output Directory: {output_dir}")
        print(f"Training Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
    
    def load_dataset(self):
        """Load and prepare dataset."""
        print("\n[1/6] Loading Dataset...")
        print("-" * 80)
        
        # Load all legal datasets
        self.dataset = DatasetLoader.load_all()
        
        print(f"✓ Total entries loaded: {len(self.dataset)}")
        
        # Extract intents and create mappings
        intents = set()
        for entry in self.dataset:
            intent = entry.get('intent', 'unknown')
            intents.add(intent)
        
        self.intent_to_id = {intent: idx for idx, intent in enumerate(sorted(intents))}
        self.id_to_intent = {idx: intent for intent, idx in self.intent_to_id.items()}
        
        print(f"✓ Unique intents: {len(self.intent_to_id)}")
        print(f"✓ Intent categories: {list(self.intent_to_id.keys())[:5]}... (showing first 5)")
        
        # Validate dataset
        validation_report = DatasetLoader.validate(self.dataset)
        print(f"✓ Validation: {validation_report['error_count']} errors, "
              f"{validation_report['warning_count']} warnings")
        
        return self.dataset
    
    def prepare_train_test_split(self, test_size=0.2, random_state=42):
        """
        Split dataset into train and test sets (80/20).
        
        Args:
            test_size: Proportion of test set (default 0.2 = 20%)
            random_state: Random seed for reproducibility
        """
        print("\n[2/6] Preparing Train/Test Split...")
        print("-" * 80)
        print(f"Configuration: {int((1-test_size)*100)}/{int(test_size*100)} train/test split")
        print(f"Random seed: {random_state}")
        
        # Prepare data for splitting
        X = []  # Questions
        y = []  # Intent labels
        metadata = []  # Full entries for reference
        
        for entry in self.dataset:
            question = entry.get('user_question', '')
            intent = entry.get('intent', 'unknown')
            
            if question and intent:
                X.append(question)
                y.append(self.intent_to_id[intent])
                metadata.append(entry)
        
        # Perform stratified split to maintain class distribution
        X_train, X_test, y_train, y_test, meta_train, meta_test = train_test_split(
            X, y, metadata,
            test_size=test_size,
            random_state=random_state,
            stratify=y
        )
        
        self.train_data = {
            'questions': X_train,
            'intents': y_train,
            'metadata': meta_train
        }
        
        self.test_data = {
            'questions': X_test,
            'intents': y_test,
            'metadata': meta_test
        }
        
        print(f"✓ Training set: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
        print(f"✓ Test set: {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")
        print(f"✓ Total samples: {len(X)}")
        
        # Show class distribution
        print("\nClass Distribution:")
        train_dist = {}
        for intent_id in y_train:
            intent = self.id_to_intent[intent_id]
            train_dist[intent] = train_dist.get(intent, 0) + 1
        
        for intent, count in sorted(train_dist.items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {intent}: {count} samples")
        print(f"  ... ({len(train_dist)} total intents)")
        
        return self.train_data, self.test_data
    
    def initialize_model(self):
        """Initialize pre-trained model."""
        print("\n[3/6] Initializing Model...")
        print("-" * 80)
        
        self.model = SentenceTransformer(self.model_name)
        
        print(f"✓ Model loaded: {self.model_name}")
        print(f"✓ Embedding dimension: {self.model.get_sentence_embedding_dimension()}")
        print(f"✓ Max sequence length: {self.model.max_seq_length}")
        
        # Show model architecture
        print("\nModel Architecture:")
        for idx, module in enumerate(self.model):
            print(f"  Layer {idx}: {module.__class__.__name__}")
        
        return self.model
    
    def train_model(self, epochs=3, batch_size=16, warmup_steps=100):
        """
        Train model using contrastive learning.
        
        Args:
            epochs: Number of training epochs
            batch_size: Batch size for training
            warmup_steps: Warmup steps for learning rate
        """
        print("\n[4/6] Training Model...")
        print("-" * 80)
        print(f"Training Configuration:")
        print(f"  Epochs: {epochs}")
        print(f"  Batch size: {batch_size}")
        print(f"  Warmup steps: {warmup_steps}")
        print(f"  Optimizer: AdamW")
        print(f"  Loss function: MultipleNegativesRankingLoss")
        
        # Prepare training examples
        train_examples = []
        
        # Create positive pairs: (question, answer) from same entry
        for i, question in enumerate(self.train_data['questions']):
            entry = self.train_data['metadata'][i]
            answer = entry.get('simplified_answer', '')
            
            if answer:
                train_examples.append(InputExample(texts=[question, answer]))
        
        print(f"\n✓ Created {len(train_examples)} training pairs")
        
        # Create DataLoader
        train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=batch_size)
        
        # Define loss function
        train_loss = losses.MultipleNegativesRankingLoss(self.model)
        
        print("\nTraining Progress:")
        print("-" * 80)
        
        # Train model
        self.model.fit(
            train_objectives=[(train_dataloader, train_loss)],
            epochs=epochs,
            warmup_steps=warmup_steps,
            output_path=self.output_dir,
            show_progress_bar=True
        )
        
        print("\n✓ Training completed!")
        print(f"✓ Model saved to: {self.output_dir}")
        
        return self.model
    
    def compute_embeddings(self):
        """Compute embeddings for train and test sets."""
        print("\n[5/6] Computing Embeddings...")
        print("-" * 80)
        
        # Compute train embeddings
        print("Computing training embeddings...")
        train_questions = self.train_data['questions']
        train_embeddings = self.model.encode(train_questions, show_progress_bar=True)
        
        # Compute test embeddings
        print("Computing test embeddings...")
        test_questions = self.test_data['questions']
        test_embeddings = self.model.encode(test_questions, show_progress_bar=True)
        
        print(f"✓ Train embeddings shape: {train_embeddings.shape}")
        print(f"✓ Test embeddings shape: {test_embeddings.shape}")
        
        # Save embeddings
        embeddings_path = os.path.join(self.output_dir, 'embeddings.pkl')
        with open(embeddings_path, 'wb') as f:
            pickle.dump({
                'train': train_embeddings,
                'test': test_embeddings,
                'train_intents': self.train_data['intents'],
                'test_intents': self.test_data['intents']
            }, f)
        
        print(f"✓ Embeddings saved to: {embeddings_path}")
        
        return train_embeddings, test_embeddings
    
    def evaluate_model(self, train_embeddings, test_embeddings, k=5):
        """
        Evaluate model performance with classification metrics.
        
        Args:
            train_embeddings: Training set embeddings
            test_embeddings: Test set embeddings
            k: Number of nearest neighbors to consider
        """
        print("\n[6/6] Evaluating Model...")
        print("=" * 80)
        
        # Predict intents for test set using k-NN
        print(f"Performing k-NN classification (k={k})...")
        predictions = []
        
        for test_emb in test_embeddings:
            # Compute similarity with all training examples
            similarities = cosine_similarity([test_emb], train_embeddings)[0]
            
            # Get top-k most similar training examples
            top_k_indices = np.argsort(similarities)[-k:][::-1]
            
            # Vote: most common intent among top-k
            top_k_intents = [self.train_data['intents'][idx] for idx in top_k_indices]
            predicted_intent = max(set(top_k_intents), key=top_k_intents.count)
            predictions.append(predicted_intent)
        
        # Get true labels
        y_true = self.test_data['intents']
        y_pred = predictions
        
        # Calculate metrics
        accuracy = accuracy_score(y_true, y_pred)
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, average='weighted', zero_division=0
        )
        
        # Print results
        print("\n" + "=" * 80)
        print("EVALUATION RESULTS")
        print("=" * 80)
        print(f"\nTest Set Size: {len(y_true)} samples")
        print(f"Number of Classes: {len(self.intent_to_id)}")
        print(f"\nOverall Metrics:")
        print(f"  Accuracy:  {accuracy:.4f} ({accuracy*100:.2f}%)")
        print(f"  Precision: {precision:.4f} ({precision*100:.2f}%)")
        print(f"  Recall:    {recall:.4f} ({recall*100:.2f}%)")
        print(f"  F1-Score:  {f1:.4f} ({f1*100:.2f}%)")
        
        # Detailed classification report
        print("\n" + "-" * 80)
        print("DETAILED CLASSIFICATION REPORT")
        print("-" * 80)
        
        # Get intent names for report
        target_names = [self.id_to_intent[i] for i in sorted(set(y_true + y_pred))]
        
        report = classification_report(
            y_true, y_pred,
            target_names=target_names,
            zero_division=0,
            output_dict=True
        )
        
        # Print per-class metrics
        print(f"\n{'Intent':<40} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'Support':<10}")
        print("-" * 86)
        
        for intent in sorted(target_names)[:10]:  # Show top 10
            if intent in report:
                metrics = report[intent]
                print(f"{intent:<40} {metrics['precision']:<12.4f} {metrics['recall']:<12.4f} "
                      f"{metrics['f1-score']:<12.4f} {int(metrics['support']):<10}")
        
        if len(target_names) > 10:
            print(f"... ({len(target_names) - 10} more intents)")
        
        # Confusion matrix analysis
        print("\n" + "-" * 80)
        print("CONFUSION ANALYSIS")
        print("-" * 80)
        
        correct = sum(1 for true, pred in zip(y_true, y_pred) if true == pred)
        incorrect = len(y_true) - correct
        
        print(f"Correct predictions: {correct}/{len(y_true)} ({correct/len(y_true)*100:.2f}%)")
        print(f"Incorrect predictions: {incorrect}/{len(y_true)} ({incorrect/len(y_true)*100:.2f}%)")
        
        # Show some misclassifications
        print("\nSample Misclassifications:")
        misclass_count = 0
        for i, (true, pred) in enumerate(zip(y_true, y_pred)):
            if true != pred and misclass_count < 3:
                true_intent = self.id_to_intent[true]
                pred_intent = self.id_to_intent[pred]
                question = self.test_data['questions'][i]
                print(f"\n  Question: {question[:60]}...")
                print(f"  True intent: {true_intent}")
                print(f"  Predicted: {pred_intent}")
                misclass_count += 1
        
        # Save evaluation results
        results = {
            'model_name': self.model_name,
            'evaluation_date': datetime.now().isoformat(),
            'dataset_size': len(self.dataset),
            'train_size': len(self.train_data['questions']),
            'test_size': len(self.test_data['questions']),
            'num_intents': len(self.intent_to_id),
            'metrics': {
                'accuracy': float(accuracy),
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1)
            },
            'classification_report': report
        }
        
        results_path = os.path.join(self.output_dir, 'evaluation_results.json')
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Evaluation results saved to: {results_path}")
        
        return results
    
    def save_training_config(self):
        """Save training configuration for reproducibility."""
        config = {
            'model_name': self.model_name,
            'training_date': datetime.now().isoformat(),
            'dataset': {
                'total_entries': len(self.dataset),
                'train_size': len(self.train_data['questions']),
                'test_size': len(self.test_data['questions']),
                'train_test_split': '80/20',
                'num_intents': len(self.intent_to_id),
                'intents': list(self.intent_to_id.keys())
            },
            'training_config': {
                'epochs': 3,
                'batch_size': 16,
                'warmup_steps': 100,
                'loss_function': 'MultipleNegativesRankingLoss',
                'optimizer': 'AdamW'
            },
            'evaluation_config': {
                'k_neighbors': 5,
                'similarity_metric': 'cosine'
            },
            'intent_mapping': self.intent_to_id
        }
        
        config_path = os.path.join(self.output_dir, 'training_config.json')
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Training configuration saved to: {config_path}")
        
        return config


def main():
    """Main training pipeline."""
    
    # Initialize trainer
    trainer = LegalModelTrainer(
        model_name='all-MiniLM-L6-v2',
        output_dir='app/models/trained'
    )
    
    # Step 1: Load dataset
    dataset = trainer.load_dataset()
    
    # Step 2: Prepare train/test split (80/20)
    train_data, test_data = trainer.prepare_train_test_split(
        test_size=0.2,
        random_state=42
    )
    
    # Step 3: Initialize model
    model = trainer.initialize_model()
    
    # Step 4: Train model
    trained_model = trainer.train_model(
        epochs=3,
        batch_size=16,
        warmup_steps=100
    )
    
    # Step 5: Compute embeddings
    train_embeddings, test_embeddings = trainer.compute_embeddings()
    
    # Step 6: Evaluate model
    results = trainer.evaluate_model(train_embeddings, test_embeddings, k=5)
    
    # Save configuration
    config = trainer.save_training_config()
    
    # Final summary
    print("\n" + "=" * 80)
    print("TRAINING COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print(f"\nModel saved to: {trainer.output_dir}")
    print(f"Accuracy: {results['metrics']['accuracy']:.4f}")
    print(f"F1-Score: {results['metrics']['f1_score']:.4f}")
    print("\nFiles generated:")
    print(f"  - {trainer.output_dir}/")
    print(f"  - {trainer.output_dir}/embeddings.pkl")
    print(f"  - {trainer.output_dir}/evaluation_results.json")
    print(f"  - {trainer.output_dir}/training_config.json")
    print("=" * 80)


if __name__ == '__main__':
    main()
