"""Spam Classifier Agent using AI/ML."""
from typing import Dict, Any, Tuple
import time

from src.agents.base_agent import BaseAgent
from src.ml import SpamClassifier
from src.database import db, SpamLog
from config.settings import settings
from config.logging_config import get_logger

logger = get_logger(__name__)


class SpamClassifierAgent(BaseAgent):
    """Agent that classifies emails as spam or legitimate using AI."""
    
    def __init__(self):
        """Initialize Spam Classifier Agent."""
        super().__init__(name="SpamClassifier", agent_type="classifier")
        self.classifier = SpamClassifier()
    
    def execute(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Classify an email as spam or not.
        
        Args:
            email_data: Parsed email dictionary
        
        Returns:
            Classification result with confidence and reasoning
        """
        start_time = time.time()
        
        try:
            message_id = email_data.get('message_id', '')
            self.logger.info(f"Classifying email: {message_id}")
            
            # Classify email
            is_spam, confidence, reasoning = self.classifier.classify_email(email_data)
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Log classification to database
            self._log_classification(
                email_data=email_data,
                is_spam=is_spam,
                confidence=confidence,
                reasoning=reasoning,
                processing_time_ms=processing_time_ms
            )
            
            # Determine action based on confidence threshold
            should_delete = (
                is_spam and 
                confidence >= settings.spam_confidence_threshold
            )
            
            result = {
                'status': 'success',
                'message_id': message_id,
                'is_spam': is_spam,
                'confidence': confidence,
                'reasoning': reasoning,
                'should_delete': should_delete,
                'processing_time_ms': processing_time_ms
            }
            
            self.logger.info(
                f"Classification result: {'SPAM' if is_spam else 'HAM'} "
                f"(confidence: {confidence:.2%}, delete: {should_delete})"
            )
            
            # Log activity
            self.log_activity(
                activity_type='classify_email',
                status='success',
                email_message_id=message_id,
                details=result,
                execution_time_ms=processing_time_ms
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error classifying email: {e}")
            
            self.log_activity(
                activity_type='classify_email',
                status='failure',
                email_message_id=email_data.get('message_id', ''),
                error_message=str(e)
            )
            
            return {
                'status': 'error',
                'error': str(e),
                'is_spam': False,
                'confidence': 0.0,
                'should_delete': False
            }
    
    def _log_classification(
        self,
        email_data: Dict[str, Any],
        is_spam: bool,
        confidence: float,
        reasoning: str,
        processing_time_ms: int
    ):
        """Log classification details to database.
        
        Args:
            email_data: Email data
            is_spam: Classification result
            confidence: Confidence score
            reasoning: Classification reasoning
            processing_time_ms: Processing time in milliseconds
        """
        try:
            with db.get_session() as session:
                spam_log = SpamLog(
                    email_message_id=email_data.get('message_id', ''),
                    model_name=self.classifier.model_name,
                    confidence_score=confidence,
                    prediction='spam' if is_spam else 'ham',
                    features_used=email_data.get('features', {}),
                    agent_name=self.name,
                    processing_time_ms=processing_time_ms,
                    reasoning=reasoning
                )
                session.add(spam_log)
                session.commit()
                
        except Exception as e:
            self.logger.error(f"Error logging classification: {e}")
    
    def batch_classify(self, emails: list) -> list:
        """Classify multiple emails in batch.
        
        Args:
            emails: List of email dictionaries
        
        Returns:
            List of classification results
        """
        self.logger.info(f"Batch classifying {len(emails)} emails")
        
        results = []
        for email in emails:
            result = self.execute(email)
            results.append(result)
        
        spam_count = sum(1 for r in results if r.get('is_spam', False))
        self.logger.info(
            f"Batch classification complete: "
            f"{spam_count}/{len(emails)} classified as spam"
        )
        
        return results
