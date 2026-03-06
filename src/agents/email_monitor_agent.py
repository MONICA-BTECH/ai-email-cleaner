"""Email Monitor Agent using Gmail Push Notifications."""
import asyncio
from typing import Dict, Any, Callable, Optional
import json
from datetime import datetime

from src.agents.base_agent import BaseAgent
from src.email_client import GmailClient, EmailParser
from config.settings import settings
from config.logging_config import get_logger

logger = get_logger(__name__)


class EmailMonitorAgent(BaseAgent):
    """Agent that monitors Gmail inbox using Push Notifications.
    
    This agent uses Gmail API's watch() feature with Google Cloud Pub/Sub
    to receive real-time notifications when new emails arrive.
    """
    
    def __init__(self, callback: Optional[Callable] = None):
        """Initialize Email Monitor Agent.
        
        Args:
            callback: Function to call when new email is detected
        """
        super().__init__(name="EmailMonitor", agent_type="monitor")
        self.gmail_client = GmailClient()
        self.email_parser = EmailParser()
        self.callback = callback
        self.watch_expiration = None
        self.history_id = None
    
    def execute(self, *args, **kwargs) -> Dict[str, Any]:
        """Execute email monitoring.
        
        Returns:
            Dictionary with monitoring status
        """
        # This method is called by the push notification handler
        # or can be called manually to check for new emails
        
        try:
            # Get unread messages
            messages = self.gmail_client.get_unread_messages(
                max_results=settings.max_emails_per_batch
            )
            
            self.logger.info(f"Found {len(messages)} unread messages")
            
            # Parse and process each message
            processed_emails = []
            for message in messages:
                parsed_email = self.email_parser.parse_message(message)
                if parsed_email:
                    processed_emails.append(parsed_email)
                    
                    # Call callback if provided
                    if self.callback:
                        try:
                            self.callback(parsed_email)
                        except Exception as e:
                            self.logger.error(f"Error in callback: {e}")
            
            return {
                'status': 'success',
                'emails_found': len(processed_emails),
                'emails': processed_emails
            }
            
        except Exception as e:
            self.logger.error(f"Error monitoring emails: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'emails_found': 0,
                'emails': []
            }
    
    def setup_push_notifications(self, pubsub_topic: str) -> bool:
        """Set up Gmail Push Notifications.
        
        Args:
            pubsub_topic: Google Cloud Pub/Sub topic name
                         Format: projects/{project-id}/topics/{topic-name}
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info(f"Setting up push notifications with topic: {pubsub_topic}")
            
            response = self.gmail_client.watch_inbox(pubsub_topic)
            
            if response:
                self.watch_expiration = response.get('expiration')
                self.history_id = response.get('historyId')
                
                self.logger.info(
                    f"Push notifications enabled. "
                    f"Expiration: {self.watch_expiration}, "
                    f"History ID: {self.history_id}"
                )
                
                self.log_activity(
                    activity_type='setup_push_notifications',
                    status='success',
                    details={
                        'topic': pubsub_topic,
                        'expiration': self.watch_expiration,
                        'history_id': self.history_id
                    }
                )
                
                return True
            else:
                self.logger.error("Failed to set up push notifications")
                return False
                
        except Exception as e:
            self.logger.error(f"Error setting up push notifications: {e}")
            self.log_activity(
                activity_type='setup_push_notifications',
                status='failure',
                error_message=str(e)
            )
            return False
    
    def handle_push_notification(self, notification_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming push notification from Pub/Sub.
        
        Args:
            notification_data: Notification data from Pub/Sub
        
        Returns:
            Processing result
        """
        try:
            self.logger.info("Received push notification")
            
            # Extract history ID from notification
            message_data = notification_data.get('message', {})
            data = message_data.get('data', '')
            
            # Decode base64 data
            import base64
            decoded_data = base64.b64decode(data).decode('utf-8')
            notification_info = json.loads(decoded_data)
            
            email_address = notification_info.get('emailAddress')
            new_history_id = notification_info.get('historyId')
            
            self.logger.info(
                f"Notification for {email_address}, "
                f"History ID: {new_history_id}"
            )
            
            # Fetch new emails
            result = self.execute()
            
            # Update history ID
            self.history_id = new_history_id
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error handling push notification: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def check_for_new_emails(self) -> Dict[str, Any]:
        """Manually check for new emails (fallback method).
        
        Returns:
            Dictionary with new emails
        """
        return self.execute()
    
    def renew_watch(self, pubsub_topic: str) -> bool:
        """Renew push notification watch (should be done before expiration).
        
        Args:
            pubsub_topic: Google Cloud Pub/Sub topic name
        
        Returns:
            True if successful, False otherwise
        """
        self.logger.info("Renewing push notification watch")
        return self.setup_push_notifications(pubsub_topic)
    
    def stop_monitoring(self) -> bool:
        """Stop push notifications.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.gmail_client.stop_watch()
            if result:
                self.logger.info("Push notifications stopped")
                self.log_activity(
                    activity_type='stop_monitoring',
                    status='success'
                )
            return result
        except Exception as e:
            self.logger.error(f"Error stopping monitoring: {e}")
            return False
