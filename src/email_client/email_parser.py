"""Email parsing utilities."""
import base64
import re
from typing import Dict, Any, Optional, List
from datetime import datetime
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

from config.logging_config import get_logger

logger = get_logger(__name__)


class EmailParser:
    """Parse Gmail API message format into structured data."""
    
    @staticmethod
    def parse_message(message: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Gmail message into structured format.
        
        Args:
            message: Gmail API message dictionary
            
        Returns:
            Parsed email data
        """
        try:
            headers = EmailParser._get_headers(message)
            payload = message.get('payload', {})
            
            # Extract basic fields
            parsed = {
                'gmail_id': message.get('id'),
                'thread_id': message.get('threadId'),
                'message_id': headers.get('Message-ID', ''),
                'sender': headers.get('From', ''),
                'subject': headers.get('Subject', ''),
                'to': headers.get('To', ''),
                'cc': headers.get('Cc', ''),
                'date': headers.get('Date', ''),
                'received_date': EmailParser._parse_date(headers.get('Date')),
                'labels': message.get('labelIds', []),
                'snippet': message.get('snippet', ''),
            }
            
            # Extract body
            body_data = EmailParser._extract_body(payload)
            parsed['body_text'] = body_data.get('text', '')
            parsed['body_html'] = body_data.get('html', '')
            parsed['body_preview'] = EmailParser._create_preview(
                body_data.get('text', '') or body_data.get('html', '')
            )
            
            # Extract sender email
            parsed['sender_email'] = EmailParser._extract_email(parsed['sender'])
            parsed['sender_name'] = EmailParser._extract_name(parsed['sender'])
            
            return parsed
            
        except Exception as e:
            logger.error(f"Error parsing message: {e}")
            return {}
    
    @staticmethod
    def _get_headers(message: Dict[str, Any]) -> Dict[str, str]:
        """Extract headers from message.
        
        Args:
            message: Gmail API message
            
        Returns:
            Dictionary of headers
        """
        headers = {}
        payload = message.get('payload', {})
        
        for header in payload.get('headers', []):
            headers[header['name']] = header['value']
        
        return headers
    
    @staticmethod
    def _extract_body(payload: Dict[str, Any]) -> Dict[str, str]:
        """Extract email body (text and HTML).
        
        Args:
            payload: Message payload
            
        Returns:
            Dictionary with 'text' and 'html' keys
        """
        body = {'text': '', 'html': ''}
        
        # Check if body is in payload
        if 'body' in payload and payload['body'].get('data'):
            mime_type = payload.get('mimeType', '')
            data = payload['body']['data']
            decoded = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            
            if 'text/plain' in mime_type:
                body['text'] = decoded
            elif 'text/html' in mime_type:
                body['html'] = decoded
        
        # Check parts for multipart messages
        if 'parts' in payload:
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')
                
                if 'body' in part and part['body'].get('data'):
                    data = part['body']['data']
                    decoded = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                    
                    if 'text/plain' in mime_type:
                        body['text'] += decoded
                    elif 'text/html' in mime_type:
                        body['html'] += decoded
                
                # Recursively check nested parts
                if 'parts' in part:
                    nested_body = EmailParser._extract_body(part)
                    body['text'] += nested_body.get('text', '')
                    body['html'] += nested_body.get('html', '')
        
        return body
    
    @staticmethod
    def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
        """Parse email date string to datetime.
        
        Args:
            date_str: Date string from email header
            
        Returns:
            datetime object or None
        """
        if not date_str:
            return None
        
        try:
            return parsedate_to_datetime(date_str)
        except Exception as e:
            logger.warning(f"Error parsing date '{date_str}': {e}")
            return None
    
    @staticmethod
    def _extract_email(from_field: str) -> str:
        """Extract email address from 'From' field.
        
        Args:
            from_field: From header value (e.g., "John Doe <john@example.com>")
            
        Returns:
            Email address
        """
        match = re.search(r'<(.+?)>', from_field)
        if match:
            return match.group(1).strip().lower()
        
        # If no angle brackets, assume entire field is email
        return from_field.strip().lower()
    
    @staticmethod
    def _extract_name(from_field: str) -> str:
        """Extract sender name from 'From' field.
        
        Args:
            from_field: From header value
            
        Returns:
            Sender name or email if name not found
        """
        # Try to extract name before email
        match = re.match(r'^(.+?)\s*<.+?>$', from_field)
        if match:
            name = match.group(1).strip()
            # Remove quotes if present
            name = name.strip('"\'')
            return name
        
        # Return email if no name found
        return EmailParser._extract_email(from_field)
    
    @staticmethod
    def _create_preview(text: str, max_length: int = 200) -> str:
        """Create a preview of email body.
        
        Args:
            text: Email body text (can be HTML)
            max_length: Maximum preview length
            
        Returns:
            Preview text
        """
        if not text:
            return ''
        
        # Remove HTML tags if present
        if '<' in text and '>' in text:
            try:
                soup = BeautifulSoup(text, 'html.parser')
                text = soup.get_text()
            except Exception:
                pass
        
        # Clean up whitespace
        text = ' '.join(text.split())
        
        # Truncate
        if len(text) > max_length:
            text = text[:max_length] + '...'
        
        return text
    
    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Extract URLs from text.
        
        Args:
            text: Text to extract URLs from
            
        Returns:
            List of URLs
        """
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        return re.findall(url_pattern, text)
    
    @staticmethod
    def has_attachments(message: Dict[str, Any]) -> bool:
        """Check if message has attachments.
        
        Args:
            message: Gmail API message
            
        Returns:
            True if message has attachments
        """
        payload = message.get('payload', {})
        
        def check_parts(parts):
            for part in parts:
                if part.get('filename'):
                    return True
                if 'parts' in part:
                    if check_parts(part['parts']):
                        return True
            return False
        
        if 'parts' in payload:
            return check_parts(payload['parts'])
        
        return False
