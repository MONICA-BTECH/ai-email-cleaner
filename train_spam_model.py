"""Fine-tune spam detection model on user's email data."""
import os
# Disable TensorFlow to avoid numpy compatibility issues
os.environ['TRANSFORMERS_NO_TF'] = '1'

import json
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer
)
from datasets import Dataset
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

def load_training_data(file_path='data/training_data.json'):
    """Load training data from JSON file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data

def prepare_dataset(data):
    """Prepare dataset for training."""
    # Split into train/test
    train_data, test_data = train_test_split(
        data, test_size=0.2, random_state=42, stratify=[d['label'] for d in data]
    )
    
    # Convert to HuggingFace Dataset
    train_dataset = Dataset.from_dict({
        'text': [d['text'] for d in train_data],
        'label': [d['label'] for d in train_data]
    })
    
    test_dataset = Dataset.from_dict({
        'text': [d['text'] for d in test_data],
        'label': [d['label'] for d in test_data]
    })
    
    return train_dataset, test_dataset

def tokenize_function(examples, tokenizer):
    """Tokenize text data."""
    return tokenizer(
        examples['text'],
        padding='max_length',
        truncation=True,
        max_length=512
    )

def compute_metrics(eval_pred):
    """Compute evaluation metrics."""
    predictions, labels = eval_pred
    predictions = predictions.argmax(axis=-1)
    
    accuracy = accuracy_score(labels, predictions)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, average='binary'
    )
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1
    }

def fine_tune_model(
    base_model='mrm8488/bert-tiny-finetuned-sms-spam-detection',
    output_dir='models/fine_tuned_spam_detector',
    num_epochs=3
):
    """Fine-tune spam detection model."""
    
    print("="*60)
    print("  AI Email Cleaner - Model Fine-Tuning")
    print("="*60)
    
    print("\n[1/7] Loading training data...")
    data = load_training_data()
    print(f"  ✓ Loaded {len(data)} samples")
    
    spam_count = sum(1 for d in data if d['label'] == 1)
    ham_count = sum(1 for d in data if d['label'] == 0)
    print(f"  ✓ Spam: {spam_count}, Ham: {ham_count}")
    
    if len(data) < 50:
        print("\n  ⚠️  WARNING: Very small dataset! Results may not be reliable.")
        print("     Consider collecting more emails before training.")
        response = input("\n  Continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("  Training cancelled.")
            return None
    
    print("\n[2/7] Preparing datasets...")
    train_dataset, test_dataset = prepare_dataset(data)
    print(f"  ✓ Train: {len(train_dataset)} samples")
    print(f"  ✓ Test: {len(test_dataset)} samples")
    
    print("\n[3/7] Loading model and tokenizer...")
    print(f"  Base model: {base_model}")
    tokenizer = AutoTokenizer.from_pretrained(base_model)
    model = AutoModelForSequenceClassification.from_pretrained(
        base_model,
        num_labels=2
    )
    print("  ✓ Model loaded")
    
    print("\n[4/7] Tokenizing datasets...")
    train_dataset = train_dataset.map(
        lambda x: tokenize_function(x, tokenizer),
        batched=True
    )
    test_dataset = test_dataset.map(
        lambda x: tokenize_function(x, tokenizer),
        batched=True
    )
    print("  ✓ Tokenization complete")
    
    print("\n[5/7] Setting up training configuration...")
    os.makedirs(output_dir, exist_ok=True)
    
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        warmup_steps=50,
        weight_decay=0.01,
        logging_dir=f'{output_dir}/logs',
        logging_steps=10,
        evaluation_strategy='epoch',
        save_strategy='epoch',
        load_best_model_at_end=True,
        metric_for_best_model='f1',
        save_total_limit=2
    )
    
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=test_dataset,
        compute_metrics=compute_metrics
    )
    print("  ✓ Training configured")
    
    print("\n[6/7] Fine-tuning model...")
    print(f"  Epochs: {num_epochs}")
    print(f"  This may take 30-60 minutes...\n")
    
    trainer.train()
    
    print("\n[7/7] Evaluating model...")
    results = trainer.evaluate()
    
    print("\n" + "="*60)
    print("  Training Complete!")
    print("="*60)
    print(f"\n  📊 Performance Metrics:")
    print(f"     Accuracy:  {results['eval_accuracy']:.2%}")
    print(f"     Precision: {results['eval_precision']:.2%}")
    print(f"     Recall:    {results['eval_recall']:.2%}")
    print(f"     F1 Score:  {results['eval_f1']:.2%}")
    
    print(f"\n  💾 Model saved to: {output_dir}")
    
    # Save tokenizer
    tokenizer.save_pretrained(output_dir)
    
    print("\n  ✓ Next steps:")
    print("     1. Update spam_classifier.py to use the new model")
    print("     2. Restart the email cleaner: python main.py")
    print("     3. Monitor confidence scores in dashboard")
    
    return results

if __name__ == "__main__":
    try:
        results = fine_tune_model()
        if results:
            print("\n✓ Fine-tuning successful!")
    except Exception as e:
        print(f"\n✗ Error during training: {e}")
        print("\nTroubleshooting:")
        print("  - Ensure 'datasets' and 'scikit-learn' are installed")
        print("  - Run: pip install datasets scikit-learn")
        print("  - Check that training data exists: data/training_data.json")
