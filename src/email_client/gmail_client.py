"""Gmail API client for email operations."""
import os
import pickle
from typing import List, Dict, Optional, Any
from datetime import datetime
import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config.settings import settings
from config.logging_config import get_logger

logger = get_logger(__name__)

# Gmail API scopes
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.labels',
    'https://mail.google.com/'  # Full access needed for permanent deletion
]


class GmailClient:
    """Gmail API client for email operations."""
    
    def __init__(self):
        """Initialize Gmail client."""
        self.service = None
        self.user_id = 'me'
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Gmail API using OAuth2."""
        creds = None
        
        # Load existing token
        if os.path.exists(settings.gmail_token_path):
            try:
                with open(settings.gmail_token_path, 'rb') as token:
                    creds = pickle.load(token)
                logger.info("Loaded existing Gmail credentials")
            except Exception as e:
                logger.warning(f"Error loading token: {e}")
        
        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    logger.info("Refreshed Gmail credentials")
                except Exception as e:
                    logger.error(f"Error refreshing credentials: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(settings.gmail_credentials_path):
                    raise FileNotFoundError(
                        f"Gmail credentials not found at {settings.gmail_credentials_path}. "
                        "Please run setup_gmail.py first."
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    settings.gmail_credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
                logger.info("Obtained new Gmail credentials")
            
            # Save credentials
            os.makedirs(os.path.dirname(settings.gmail_token_path), exist_ok=True)
            with open(settings.gmail_token_path, 'wb') as token:
                pickle.dump(creds, token)
            logger.info(f"Saved credentials to {settings.gmail_token_path}")
        
        # Build service
        try:
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail API service initialized successfully")
        except Exception as e:
            logger.error(f"Error building Gmail service: {e}")
            raise
    
    def get_unread_messages(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """Get unread messages from inbox.
        
        Args:
            max_results: Maximum number of messages to retrieve
            
        Returns:
            List of message dictionaries
        """
        try:
            results = self.service.users().messages().list(
                userId=self.user_id,
                labelIds=['INBOX', 'UNREAD'],
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            logger.info(f"Found {len(messages)} unread messages")
            
            # Fetch full message details
            full_messages = []
            for msg in messages:
                full_msg = self.get_message(msg['id'])
                if full_msg:
                    full_messages.append(full_msg)
            
            return full_messages
            
        except HttpError as error:
            logger.error(f"Error fetching unread messages: {error}")
            return []
    
    def get_message(self, msg_id: str) -> Optional[Dict[str, Any]]:
        """Get full message details.
        
        Args:
            msg_id: Gmail message ID
            
        Returns:
            Message dictionary or None
        """
        try:
            message = self.service.users().messages().get(
                userId=self.user_id,
                id=msg_id,
                format='full'
            ).execute()
            
            return message
            
        except HttpError as error:
            logger.error(f"Error fetching message {msg_id}: {error}")
            return None
    
    def delete_message(self, msg_id: str) -> bool:
        """Permanently delete a message.
        
        Args:
            msg_id: Gmail message ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().delete(
                userId=self.user_id,
                id=msg_id
            ).execute()
            
            logger.info(f"Deleted message {msg_id}")
            return True
            
        except HttpError as error:
            logger.error(f"Error deleting message {msg_id}: {error}")
            return False
    
    def trash_message(self, msg_id: str) -> bool:
        """Move message to trash (recoverable).
        
        Args:
            msg_id: Gmail message ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().trash(
                userId=self.user_id,
                id=msg_id
            ).execute()
            
            logger.info(f"Moved message {msg_id} to trash")
            return True
            
        except HttpError as error:
            logger.error(f"Error trashing message {msg_id}: {error}")
            return False
    
    def mark_as_read(self, msg_id: str) -> bool:
        """Mark message as read.
        
        Args:
            msg_id: Gmail message ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().modify(
                userId=self.user_id,
                id=msg_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
            logger.debug(f"Marked message {msg_id} as read")
            return True
            
        except HttpError as error:
            logger.error(f"Error marking message {msg_id} as read: {error}")
            return False
    
    def add_label(self, msg_id: str, label_id: str) -> bool:
        """Add label to message.
        
        Args:
            msg_id: Gmail message ID
            label_id: Label ID to add
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().modify(
                userId=self.user_id,
                id=msg_id,
                body={'addLabelIds': [label_id]}
            ).execute()
            
            logger.debug(f"Added label {label_id} to message {msg_id}")
            return True
            
        except HttpError as error:
            logger.error(f"Error adding label to message {msg_id}: {error}")
            return False
    
    def watch_inbox(self, topic_name: str) -> Dict[str, Any]:
        """Set up push notifications for inbox changes.
        
        Args:
            topic_name: Google Cloud Pub/Sub topic name
            
        Returns:
            Watch response dictionary
        """
        try:
            request = {
                'labelIds': ['INBOX'],
                'topicName': topic_name
            }
            
            response = self.service.users().watch(
                userId=self.user_id,
                body=request
            ).execute()
            
            logger.info(f"Set up inbox watch: {response}")
            return response
            
        except HttpError as error:
            logger.error(f"Error setting up inbox watch: {error}")
            return {}
    
    def stop_watch(self) -> bool:
        """Stop push notifications.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().stop(userId=self.user_id).execute()
            logger.info("Stopped inbox watch")
            return True
            
        except HttpError as error:
            logger.error(f"Error stopping inbox watch: {error}")
            return False
