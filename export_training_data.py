"""Export training data from database for model fine-tuning."""
from src.database import db, Email
import json
import os

def export_training_data(output_file='data/training_data.json'):
    """Export emails from database for training."""
    
    # Ensure data directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with db.get_session() as session:
        # Get all processed emails
        emails = session.query(Email).all()
        
        training_data = []
        for email in emails:
            # Combine subject and body for training
            text = f"{email.subject or ''} {email.body_preview or ''}"
            
            training_data.append({
                'text': text.strip(),
                'label': 1 if email.is_spam else 0,  # 1=spam, 0=ham
                'sender': email.sender,
                'confidence': email.spam_confidence
            })
        
        # Save to JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(training_data, f, indent=2, ensure_ascii=False)
        
        spam_count = sum(1 for d in training_data if d['label'] == 1)
        ham_count = sum(1 for d in training_data if d['label'] == 0)
        
        print(f"✓ Exported {len(training_data)} emails")
        print(f"  Spam: {spam_count} ({spam_count/len(training_data)*100:.1f}%)")
        print(f"  Ham: {ham_count} ({ham_count/len(training_data)*100:.1f}%)")
        print(f"  Saved to: {output_file}")
        
        return len(training_data), spam_count, ham_count

if __name__ == "__main__":
    export_training_data()
