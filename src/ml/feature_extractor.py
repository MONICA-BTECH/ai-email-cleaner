"""Feature extraction for spam detection."""
import re
from typing import Dict, Any, List
from urllib.parse import urlparse
import string

from config.logging_config import get_logger

logger = get_logger(__name__)


class FeatureExtractor:
    """Extract features from emails for spam classification."""
    
    # Common spam keywords
    SPAM_KEYWORDS = [
        'free', 'winner', 'cash', 'prize', 'congratulations', 'click here',
        'limited time', 'act now', 'urgent', 'viagra', 'cialis', 'lottery',
        'inheritance', 'nigerian prince', 'bank account', 'verify account',
        'suspended account', 'confirm identity', 'click below', 'unsubscribe',
        'earn money', 'work from home', 'make money fast', 'lose weight',
        'credit card', 'social security', 'tax refund', 'irs'
    ]
    
    # Suspicious TLDs
    SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work']
    
    @staticmethod
    def extract_features(email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract all features from email.
        
        Args:
            email_data: Parsed email dictionary
            
        Returns:
            Dictionary of extracted features
        """
        features = {}
        
        # Text content
        subject = email_data.get('subject', '')
        body = email_data.get('body_text', '') or email_data.get('body_html', '')
        sender = email_data.get('sender_email', '')
        
        # Basic features
        features['subject_length'] = len(subject)
        features['body_length'] = len(body)
        features['has_subject'] = len(subject) > 0
        
        # Sender features
        features.update(FeatureExtractor._extract_sender_features(sender))
        
        # Subject features
        features.update(FeatureExtractor._extract_text_features(subject, prefix='subject_'))
        
        # Body features
        features.update(FeatureExtractor._extract_text_features(body, prefix='body_'))
        
        # URL features
        urls = FeatureExtractor._extract_urls(body + ' ' + subject)
        features.update(FeatureExtractor._extract_url_features(urls))
        
        # Spam keyword features
        features.update(FeatureExtractor._extract_keyword_features(subject, body))
        
        # Formatting features
        features.update(FeatureExtractor._extract_formatting_features(subject, body))
        
        return features
    
    @staticmethod
    def _extract_sender_features(sender: str) -> Dict[str, Any]:
        """Extract features from sender email.
        
        Args:
            sender: Sender email address
            
        Returns:
            Dictionary of sender features
        """
        features = {}
        
        # Domain features
        if '@' in sender:
            domain = sender.split('@')[1].lower()
            features['sender_domain'] = domain
            features['sender_is_freemail'] = domain in [
                'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
                'aol.com', 'mail.com', 'protonmail.com'
            ]
            
            # Check for suspicious TLD
            features['sender_suspicious_tld'] = any(
                domain.endswith(tld) for tld in FeatureExtractor.SUSPICIOUS_TLDS
            )
        else:
            features['sender_domain'] = ''
            features['sender_is_freemail'] = False
            features['sender_suspicious_tld'] = False
        
        # Sender name features
        features['sender_has_numbers'] = bool(re.search(r'\d', sender))
        features['sender_length'] = len(sender)
        
        return features
    
    @staticmethod
    def _extract_text_features(text: str, prefix: str = '') -> Dict[str, Any]:
        """Extract features from text (subject or body).
        
        Args:
            text: Text to analyze
            prefix: Prefix for feature names
            
        Returns:
            Dictionary of text features
        """
        features = {}
        
        if not text:
            return {
                f'{prefix}uppercase_ratio': 0.0,
                f'{prefix}exclamation_count': 0,
                f'{prefix}question_count': 0,
                f'{prefix}word_count': 0,
            }
        
        # Uppercase ratio
        letters = [c for c in text if c.isalpha()]
        if letters:
            uppercase_count = sum(1 for c in letters if c.isupper())
            features[f'{prefix}uppercase_ratio'] = uppercase_count / len(letters)
        else:
            features[f'{prefix}uppercase_ratio'] = 0.0
        
        # Punctuation counts
        features[f'{prefix}exclamation_count'] = text.count('!')
        features[f'{prefix}question_count'] = text.count('?')
        
        # Word count
        words = text.split()
        features[f'{prefix}word_count'] = len(words)
        
        # Special characters
        features[f'{prefix}dollar_sign_count'] = text.count('$')
        features[f'{prefix}percent_sign_count'] = text.count('%')
        
        return features
    
    @staticmethod
    def _extract_urls(text: str) -> List[str]:
        """Extract URLs from text.
        
        Args:
            text: Text to extract URLs from
            
        Returns:
            List of URLs
        """
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        return re.findall(url_pattern, text)
    
    @staticmethod
    def _extract_url_features(urls: List[str]) -> Dict[str, Any]:
        """Extract features from URLs.
        
        Args:
            urls: List of URLs
            
        Returns:
            Dictionary of URL features
        """
        features = {
            'url_count': len(urls),
            'has_urls': len(urls) > 0,
            'suspicious_url_count': 0,
            'ip_address_url_count': 0,
        }
        
        for url in urls:
            try:
                parsed = urlparse(url)
                domain = parsed.netloc.lower()
                
                # Check for IP address
                if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', domain):
                    features['ip_address_url_count'] += 1
                
                # Check for suspicious TLD
                if any(domain.endswith(tld) for tld in FeatureExtractor.SUSPICIOUS_TLDS):
                    features['suspicious_url_count'] += 1
                
            except Exception as e:
                logger.debug(f"Error parsing URL {url}: {e}")
        
        return features
    
    @staticmethod
    def _extract_keyword_features(subject: str, body: str) -> Dict[str, Any]:
        """Extract spam keyword features.
        
        Args:
            subject: Email subject
            body: Email body
            
        Returns:
            Dictionary of keyword features
        """
        text = (subject + ' ' + body).lower()
        
        features = {
            'spam_keyword_count': 0,
            'spam_keywords_found': [],
        }
        
        for keyword in FeatureExtractor.SPAM_KEYWORDS:
            if keyword in text:
                features['spam_keyword_count'] += 1
                features['spam_keywords_found'].append(keyword)
        
        return features
    
    @staticmethod
    def _extract_formatting_features(subject: str, body: str) -> Dict[str, Any]:
        """Extract formatting-related features.
        
        Args:
            subject: Email subject
            body: Email body
            
        Returns:
            Dictionary of formatting features
        """
        features = {}
        
        # HTML detection
        features['has_html'] = bool(re.search(r'<[^>]+>', body))
        
        # All caps words
        words = (subject + ' ' + body).split()
        all_caps_words = [w for w in words if w.isupper() and len(w) > 2]
        features['all_caps_word_count'] = len(all_caps_words)
        
        # Repeated characters (e.g., "FREEEEE")
        features['has_repeated_chars'] = bool(re.search(r'(.)\1{3,}', subject + body))
        
        # Multiple exclamation/question marks
        features['multiple_exclamation'] = bool(re.search(r'!{2,}', subject + body))
        features['multiple_question'] = bool(re.search(r'\?{2,}', subject + body))
        
        return features
    
    @staticmethod
    def get_feature_vector(features: Dict[str, Any]) -> List[float]:
        """Convert feature dictionary to numeric vector.
        
        Args:
            features: Dictionary of features
            
        Returns:
            List of numeric feature values
        """
        # Define feature order for consistency
        numeric_features = [
            'subject_length', 'body_length', 'has_subject',
            'sender_is_freemail', 'sender_suspicious_tld', 'sender_has_numbers',
            'sender_length', 'subject_uppercase_ratio', 'subject_exclamation_count',
            'subject_question_count', 'subject_word_count', 'subject_dollar_sign_count',
            'subject_percent_sign_count', 'body_uppercase_ratio', 'body_exclamation_count',
            'body_question_count', 'body_word_count', 'body_dollar_sign_count',
            'body_percent_sign_count', 'url_count', 'has_urls', 'suspicious_url_count',
            'ip_address_url_count', 'spam_keyword_count', 'has_html',
            'all_caps_word_count', 'has_repeated_chars', 'multiple_exclamation',
            'multiple_question'
        ]
        
        vector = []
        for feature_name in numeric_features:
            value = features.get(feature_name, 0)
            # Convert boolean to int
            if isinstance(value, bool):
                value = int(value)
            vector.append(float(value))
        
        return vector
