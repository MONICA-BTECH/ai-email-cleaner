"""Coordinator Agent for orchestrating multi-agent workflow."""
from typing import Dict, Any, List
import asyncio
from datetime import datetime

from src.agents.base_agent import BaseAgent
from src.agents.email_monitor_agent import EmailMonitorAgent
from src.agents.spam_classifier_agent import SpamClassifierAgent
from src.agents.action_agent import ActionAgent
from config.settings import settings
from config.logging_config import get_logger

logger = get_logger(__name__)


class CoordinatorAgent(BaseAgent):
    """Coordinator agent that orchestrates the email processing workflow."""
    
    def __init__(self):
        """Initialize Coordinator Agent."""
        super().__init__(name="Coordinator", agent_type="coordinator")
        
        # Initialize sub-agents
        self.monitor_agent = EmailMonitorAgent(callback=self.process_new_email)
        self.classifier_agent = SpamClassifierAgent()
        self.action_agent = ActionAgent()
        
        self.logger.info("Coordinator initialized with all sub-agents")
    
    def execute(self, *args, **kwargs) -> Dict[str, Any]:
        """Execute the main coordination workflow.
        
        Returns:
            Workflow execution result
        """
        try:
            # Check for new emails
            result = self.monitor_agent.check_for_new_emails()
            
            if result['status'] == 'success':
                emails = result.get('emails', [])
                self.logger.info(f"Processing {len(emails)} emails")
                
                processed_results = []
                for email in emails:
                    email_result = self.process_email(email)
                    processed_results.append(email_result)
                
                return {
                    'status': 'success',
                    'emails_processed': len(processed_results),
                    'results': processed_results
                }
            else:
                return result
                
        except Exception as e:
            self.logger.error(f"Error in coordinator execution: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def process_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single email through the complete workflow.
        
        Args:
            email_data: Parsed email dictionary
        
        Returns:
            Processing result
        """
        message_id = email_data.get('message_id', 'unknown')
        
        try:
            self.logger.info(f"Processing email: {message_id}")
            
            # Step 1: Classify email
            classification_result = self.classifier_agent.execute(email_data)
            
            if classification_result['status'] != 'success':
                self.logger.error(f"Classification failed for {message_id}")
                return {
                    'message_id': message_id,
                    'status': 'classification_failed',
                    'error': classification_result.get('error')
                }
            
            # Step 2: Decide action based on classification
            should_delete = classification_result.get('should_delete', False)
            is_spam = classification_result.get('is_spam', False)
            confidence = classification_result.get('confidence', 0.0)
            
            self.logger.info(
                f"Email {message_id}: "
                f"spam={is_spam}, confidence={confidence:.2%}, "
                f"delete={should_delete}"
            )
            
            # Step 3: Execute action if needed
            action_result = None
            if should_delete:
                action_result = self.action_agent.execute(
                    email_data=email_data,
                    action='delete',
                    classification_result=classification_result
                )
            else:
                # Just mark as read if not spam
                action_result = self.action_agent.execute(
                    email_data=email_data,
                    action='mark_read',
                    classification_result=classification_result
                )
            
            # Log workflow completion
            self.log_activity(
                activity_type='process_email',
                status='success',
                email_message_id=message_id,
                details={
                    'is_spam': is_spam,
                    'confidence': confidence,
                    'action_taken': action_result.get('action') if action_result else 'none'
                }
            )
            
            return {
                'message_id': message_id,
                'status': 'success',
                'classification': classification_result,
                'action': action_result
            }
            
        except Exception as e:
            self.logger.error(f"Error processing email {message_id}: {e}")
            
            self.log_activity(
                activity_type='process_email',
                status='failure',
                email_message_id=message_id,
                error_message=str(e)
            )
            
            return {
                'message_id': message_id,
                'status': 'error',
                'error': str(e)
            }
    
    def process_new_email(self, email_data: Dict[str, Any]):
        """Callback function for when a new email is detected.
        
        This is called by the EmailMonitorAgent when a push notification
        is received or when polling detects a new email.
        
        Args:
            email_data: Parsed email dictionary
        """
        self.logger.info(f"New email detected: {email_data.get('message_id')}")
        
        # Process the email through the workflow
        result = self.process_email(email_data)
        
        # Log result
        if result['status'] == 'success':
            self.logger.info(f"Successfully processed new email: {result['message_id']}")
        else:
            self.logger.error(f"Failed to process new email: {result.get('error')}")
    
    def setup_push_notifications(self, pubsub_topic: str) -> bool:
        """Set up Gmail Push Notifications.
        
        Args:
            pubsub_topic: Google Cloud Pub/Sub topic name
        
        Returns:
            True if successful
        """
        return self.monitor_agent.setup_push_notifications(pubsub_topic)
    
    def handle_push_notification(self, notification_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming push notification.
        
        Args:
            notification_data: Notification data from Pub/Sub
        
        Returns:
            Processing result
        """
        return self.monitor_agent.handle_push_notification(notification_data)
    
    def batch_process_emails(self, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process multiple emails in batch.
        
        Args:
            emails: List of email dictionaries
        
        Returns:
            List of processing results
        """
        self.logger.info(f"Batch processing {len(emails)} emails")
        
        results = []
        for email in emails:
            result = self.process_email(email)
            results.append(result)
        
        success_count = sum(1 for r in results if r['status'] == 'success')
        self.logger.info(
            f"Batch processing complete: {success_count}/{len(emails)} successful"
        )
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get processing statistics.
        
        Returns:
            Dictionary with statistics
        """
        from src.database import db, Email, SpamLog, AgentActivity
        from sqlalchemy import func
        
        try:
            with db.get_session() as session:
                # Email statistics
                total_emails = session.query(func.count(Email.id)).scalar() or 0
                spam_emails = session.query(func.count(Email.id)).filter(
                    Email.is_spam == True
                ).scalar() or 0
                deleted_emails = session.query(func.count(Email.id)).filter(
                    Email.action_taken == 'deleted'
                ).scalar() or 0
                
                # Agent activity statistics
                total_activities = session.query(func.count(AgentActivity.id)).scalar() or 0
                successful_activities = session.query(func.count(AgentActivity.id)).filter(
                    AgentActivity.status == 'success'
                ).scalar() or 0
                
                return {
                    'total_emails_processed': total_emails,
                    'spam_detected': spam_emails,
                    'emails_deleted': deleted_emails,
                    'total_agent_activities': total_activities,
                    'successful_activities': successful_activities,
                    'success_rate': (successful_activities / total_activities * 100) if total_activities > 0 else 0
                }
                
        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            return {}
