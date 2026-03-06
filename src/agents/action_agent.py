"""Action Agent for executing email operations."""
from typing import Dict, Any
from datetime import datetime

from src.agents.base_agent import BaseAgent
from src.email_client import GmailClient
from src.database import db, Email
from config.settings import settings
from config.logging_config import get_logger

logger = get_logger(__name__)


class ActionAgent(BaseAgent):
    """Agent that executes actions on emails (delete, mark as read, etc.)."""
    
    def __init__(self):
        """Initialize Action Agent."""
        super().__init__(name="ActionExecutor", agent_type="action")
        self.gmail_client = GmailClient()
        self.deletion_count = 0
        self.deletion_hour_start = datetime.now()
    
    def execute(
        self,
        email_data: Dict[str, Any],
        action: str = 'delete',
        classification_result: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute action on an email.
        
        Args:
            email_data: Parsed email dictionary
            action: Action to perform ('delete', 'trash', 'mark_read')
            classification_result: Classification result from SpamClassifierAgent
        
        Returns:
            Action result
        """
        gmail_id = email_data.get('gmail_id')
        message_id = email_data.get('message_id')
        
        if not gmail_id:
            return {
                'status': 'error',
                'error': 'Missing gmail_id'
            }
        
        try:
            # Safety checks
            if action == 'delete':
                # Check if deletion is enabled
                if not settings.enable_auto_delete:
                    self.logger.warning(
                        f"Auto-delete disabled. Would delete: {message_id}"
                    )
                    return self._dry_run_result(email_data, action)
                
                # Check dry run mode
                if settings.dry_run_mode:
                    self.logger.info(
                        f"DRY RUN: Would delete email {message_id}"
                    )
                    return self._dry_run_result(email_data, action)
                
                # Check rate limit
                if not self._check_rate_limit():
                    self.logger.warning(
                        f"Rate limit exceeded. Skipping deletion of {message_id}"
                    )
                    return {
                        'status': 'rate_limited',
                        'message': 'Deletion rate limit exceeded'
                    }
            
            # Execute action
            if action == 'delete':
                success = self._delete_email(gmail_id, email_data, classification_result)
            elif action == 'trash':
                success = self._trash_email(gmail_id, email_data)
            elif action == 'mark_read':
                success = self._mark_as_read(gmail_id, email_data, classification_result)
            else:
                return {
                    'status': 'error',
                    'error': f'Unknown action: {action}'
                }
            
            if success:
                self.log_activity(
                    activity_type=f'{action}_email',
                    status='success',
                    email_message_id=message_id,
                    details={'action': action}
                )
                
                return {
                    'status': 'success',
                    'action': action,
                    'message_id': message_id
                }
            else:
                return {
                    'status': 'error',
                    'error': f'Failed to {action} email'
                }
                
        except Exception as e:
            self.logger.error(f"Error executing action {action}: {e}")
            
            self.log_activity(
                activity_type=f'{action}_email',
                status='failure',
                email_message_id=message_id,
                error_message=str(e)
            )
            
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _delete_email(
        self,
        gmail_id: str,
        email_data: Dict[str, Any],
        classification_result: Dict[str, Any] = None
    ) -> bool:
        """Permanently delete an email.
        
        Args:
            gmail_id: Gmail message ID
            email_data: Email data
            classification_result: Classification result
        
        Returns:
            True if successful
        """
        self.logger.info(f"Deleting email: {email_data.get('message_id')}")
        
        # Delete from Gmail
        success = self.gmail_client.delete_message(gmail_id)
        
        if success:
            # Update database
            self._update_email_record(
                email_data=email_data,
                action='deleted',
                classification_result=classification_result
            )
            
            # Update deletion counter
            self._increment_deletion_count()
            
            self.logger.info(
                f"Successfully deleted email from {email_data.get('sender_email')}"
            )
        
        return success
    
    def _trash_email(self, gmail_id: str, email_data: Dict[str, Any]) -> bool:
        """Move email to trash (recoverable).
        
        Args:
            gmail_id: Gmail message ID
            email_data: Email data
        
        Returns:
            True if successful
        """
        self.logger.info(f"Moving to trash: {email_data.get('message_id')}")
        
        success = self.gmail_client.trash_message(gmail_id)
        
        if success:
            self._update_email_record(email_data, action='trashed')
        
        return success
    
    def _mark_as_read(
        self,
        gmail_id: str,
        email_data: Dict[str, Any],
        classification_result: Dict[str, Any] = None
    ) -> bool:
        """Mark email as read.
        
        Args:
            gmail_id: Gmail message ID
            email_data: Email data
            classification_result: Classification result from SpamClassifierAgent
        
        Returns:
            True if successful
        """
        success = self.gmail_client.mark_as_read(gmail_id)
        
        if success:
            # Update database record for all processed emails
            self._update_email_record(email_data, action='processed', classification_result=classification_result)
        
        return success
    
    def _update_email_record(
        self,
        email_data: Dict[str, Any],
        action: str,
        classification_result: Dict[str, Any] = None
    ):
        """Update email record in database.
        
        Args:
            email_data: Email data
            action: Action taken
            classification_result: Classification result
        """
        try:
            with db.get_session() as session:
                # Check if email already exists
                existing = session.query(Email).filter_by(
                    message_id=email_data.get('message_id')
                ).first()
                
                if existing:
                    # Update existing record
                    existing.action_taken = action
                    if action == 'deleted':
                        existing.deleted_at = datetime.now()
                else:
                    # Create new record
                    email = Email(
                        message_id=email_data.get('message_id', ''),
                        gmail_id=email_data.get('gmail_id', ''),
                        thread_id=email_data.get('thread_id', ''),
                        sender=email_data.get('sender', ''),
                        subject=email_data.get('subject', ''),
                        received_date=email_data.get('received_date'),
                        body_preview=email_data.get('body_preview', ''),
                        is_spam=classification_result.get('is_spam', False) if classification_result else False,
                        spam_confidence=classification_result.get('confidence', 0.0) if classification_result else 0.0,
                        classification_reason=classification_result.get('reasoning', '') if classification_result else '',
                        action_taken=action,
                        deleted_at=datetime.now() if action == 'deleted' else None
                    )
                    session.add(email)
                
                session.commit()
                
        except Exception as e:
            self.logger.error(f"Error updating email record: {e}")
    
    def _check_rate_limit(self) -> bool:
        """Check if deletion rate limit is exceeded.
        
        Returns:
            True if within limit, False otherwise
        """
        # Reset counter if hour has passed
        now = datetime.now()
        if (now - self.deletion_hour_start).total_seconds() >= 3600:
            self.deletion_count = 0
            self.deletion_hour_start = now
        
        # Check limit
        if self.deletion_count >= settings.max_deletions_per_hour:
            return False
        
        return True
    
    def _increment_deletion_count(self):
        """Increment deletion counter."""
        self.deletion_count += 1
        self.logger.debug(
            f"Deletion count: {self.deletion_count}/{settings.max_deletions_per_hour}"
        )
    
    def _dry_run_result(self, email_data: Dict[str, Any], action: str) -> Dict[str, Any]:
        """Return dry run result.
        
        Args:
            email_data: Email data
            action: Action that would be performed
        
        Returns:
            Dry run result
        """
        self.logger.info(
            f"DRY RUN: Would {action} email from {email_data.get('sender_email')} "
            f"with subject: {email_data.get('subject', '')[:50]}"
        )
        
        return {
            'status': 'dry_run',
            'action': action,
            'message_id': email_data.get('message_id'),
            'message': f'Dry run: would {action} this email'
        }
