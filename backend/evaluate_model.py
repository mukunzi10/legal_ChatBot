"""
Quick Model Evaluation Script
Evaluates the current retrieval system with Accuracy, Precision, Recall, F1-Score
Uses existing embeddings and 80/20 split
"""

import json
import os
import numpy as np
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report
from sklearn.metrics.pairwise import cosine_similarity

import sys
sys.path.insert(0, os.path.dirname(__file__))
from app.services.dataset_loader import DatasetLoader
from app.services.retrieval_engine import RetrievalEngine


def evaluate_current_system():
    """Evaluate the current system with classification metrics."""
    
    print("="*80)
    print("RWANDAN LEGAL AI - MODEL EVALUATION")
    print("="*80)
    print(f"Evaluation Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # Load dataset
    print("\n[1/4] Loading Dataset...")
    print("-" * 80)
    dataset = DatasetLoader.load_all()
    print(f"✓ Total entries: {len(dataset)}")
    
    # Extract intents
    intent_to_id = {}
    intents = set()
    for entry in dataset:
        intent = entry.get('intent', 'unknown')
        intents.add(intent)
    
    intent_to_id = {intent: idx for idx, intent in enumerate(sorted(intents))}
    id_to_intent = {idx: intent for intent, idx in intent_to_id.items()}
    print(f"✓ Unique intents: {len(intent_to_id)}")
    
    # Prepare data
    X = []  # Questions
    y = []  # Intent IDs
    entries = []
    
    for entry in dataset:
        question = entry.get('user_question', '')
        intent = entry.get('intent', 'unknown')
        
        if question and intent:
            X.append(question)
            y.append(intent_to_id[intent])
            entries.append(entry)
    
    # Train/test split (80/20)
    print("\n[2/4] Preparing Train/Test Split...")
    print("-" * 80)
    print("Configuration: 80/20 train/test split")
    
    X_train, X_test, y_train, y_test, entries_train, entries_test = train_test_split(
        X, y, entries,
        test_size=0.2,
        random_state=42,
        stratify=y
    )
    
    print(f"✓ Training set: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
    print(f"✓ Test set: {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")
    
    # Initialize retrieval engine
    print("\n[3/4] Computing Embeddings...")
    print("-" * 80)
    
    retrieval_engine = RetrievalEngine(entries_train, mode='semantic')
    
    # Get train embeddings (already computed)
    train_embeddings = retrieval_engine.embeddings_cache
    print(f"✓ Train embeddings: {train_embeddings.shape}")
    
    # Compute test embeddings
    test_embeddings = retrieval_engine.embedding_model.encode(X_test, show_progress_bar=True)
    print(f"✓ Test embeddings: {test_embeddings.shape}")
    
    # Evaluate
    print("\n[4/4] Evaluating Model...")
    print("=" * 80)
    
    # Predict using k-NN (k=5)
    k = 5
    predictions = []
    
    print(f"Performing k-NN classification (k={k})...")
    for test_emb in test_embeddings:
        # Compute similarity with training examples
        similarities = cosine_similarity([test_emb], train_embeddings)[0]
        
        # Get top-k
        top_k_indices = np.argsort(similarities)[-k:][::-1]
        
        # Vote
        top_k_intents = [y_train[idx] for idx in top_k_indices]
        predicted_intent = max(set(top_k_intents), key=top_k_intents.count)
        predictions.append(predicted_intent)
    
    # Calculate metrics
    y_true = y_test
    y_pred = predictions
    
    accuracy = accuracy_score(y_true, y_pred)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, average='weighted', zero_division=0
    )
    
    # Print results
    print("\n" + "=" * 80)
    print("EVALUATION RESULTS")
    print("=" * 80)
    print(f"\nDataset Configuration:")
    print(f"  Total samples: {len(X)}")
    print(f"  Training samples: {len(X_train)} (80%)")
    print(f"  Test samples: {len(X_test)} (20%)")
    print(f"  Number of intents: {len(intent_to_id)}")
    
    print(f"\nClassification Metrics:")
    print(f"  Accuracy:  {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"  Precision: {precision:.4f} ({precision*100:.2f}%)")
    print(f"  Recall:    {recall:.4f} ({recall*100:.2f}%)")
    print(f"  F1-Score:  {f1:.4f} ({f1*100:.2f}%)")
    
    # Per-class metrics
    print("\n" + "-" * 80)
    print("PER-CLASS METRICS")
    print("-" * 80)
    
    target_names = [id_to_intent[i] for i in sorted(set(y_true + y_pred))]
    report = classification_report(
        y_true, y_pred,
        target_names=target_names,
        zero_division=0,
        output_dict=True
    )
    
    print(f"\n{'Intent':<40} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'Support':<10}")
    print("-" * 86)
    
    for intent in sorted(target_names)[:15]:  # Show top 15
        if intent in report:
            metrics = report[intent]
            print(f"{intent:<40} {metrics['precision']:<12.4f} {metrics['recall']:<12.4f} "
                  f"{metrics['f1-score']:<12.4f} {int(metrics['support']):<10}")
    
    if len(target_names) > 15:
        print(f"... ({len(target_names) - 15} more intents)")
    
    # Confusion analysis
    print("\n" + "-" * 80)
    print("CONFUSION ANALYSIS")
    print("-" * 80)
    
    correct = sum(1 for true, pred in zip(y_true, y_pred) if true == pred)
    incorrect = len(y_true) - correct
    
    print(f"Correct predictions: {correct}/{len(y_true)} ({correct/len(y_true)*100:.2f}%)")
    print(f"Incorrect predictions: {incorrect}/{len(y_true)} ({incorrect/len(y_true)*100:.2f}%)")
    
    # Sample misclassifications
    print("\nSample Misclassifications:")
    misclass_count = 0
    for i, (true, pred) in enumerate(zip(y_true, y_pred)):
        if true != pred and misclass_count < 5:
            true_intent = id_to_intent[true]
            pred_intent = id_to_intent[pred]
            question = X_test[i]
            print(f"\n  [{misclass_count + 1}] Question: {question[:70]}...")
            print(f"      True intent: {true_intent}")
            print(f"      Predicted: {pred_intent}")
            misclass_count += 1
    
    # Save results
    results = {
        'evaluation_date': datetime.now().isoformat(),
        'model': 'all-MiniLM-L6-v2',
        'dataset': {
            'total_samples': len(X),
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'num_intents': len(intent_to_id),
            'split_ratio': '80/20'
        },
        'metrics': {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1)
        },
        'per_class_metrics': report
    }
    
    output_path = 'app/data/model_evaluation_results.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Results saved to: {output_path}")
    
    print("\n" + "=" * 80)
    print("EVALUATION COMPLETED")
    print("=" * 80)
    
    return results


if __name__ == '__main__':
    evaluate_current_system()
