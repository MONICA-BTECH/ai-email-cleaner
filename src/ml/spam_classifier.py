"""Spam classification using machine learning."""
from typing import Dict, Any, Tuple
import os
import numpy as np

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError as e:
    TRANSFORMERS_AVAILABLE = False
    pipeline = None
    AutoTokenizer = None
    AutoModelForSequenceClassification = None
    torch = None

from config.settings import settings
from config.logging_config import get_logger
from src.ml.feature_extractor import FeatureExtractor

logger = get_logger(__name__)


class SpamClassifier:
    """AI-powered spam classifier using transformer models."""
    
    def __init__(self, model_name: str = "mrm8488/bert-tiny-finetuned-sms-spam-detection"):
        """Initialize spam classifier.
        
        Args:
            model_name: HuggingFace model name for spam detection
        """
        self.model_name = model_name
        self.feature_extractor = FeatureExtractor()
        self.classifier = None
        self.tokenizer = None
        self.model = None
        
        # Load model
        self._load_model()
    
    def _load_model(self):
        """Load the transformer model for spam detection."""
        if not TRANSFORMERS_AVAILABLE:
            logger.warning("Transformers library not available. Using rule-based classification only.")
            return

        try:
            logger.info(f"Loading spam classification model: {self.model_name}")
            
            # Set up device
            device = 0 if torch and torch.cuda.is_available() else -1
            
            # Load pipeline
            self.classifier = pipeline(
                "text-classification",
                model=self.model_name,
                device=device
            )
            
            logger.info(f"Model loaded successfully on {'GPU' if device == 0 else 'CPU'}")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            logger.warning("Falling back to rule-based classification")
            self.classifier = None
    
    def classify_email(self, email_data: Dict[str, Any]) -> Tuple[bool, float, str]:
        """Classify email as spam or not.
        
        Args:
            email_data: Parsed email dictionary
            
        Returns:
            Tuple of (is_spam, confidence, reasoning)
        """
        # Extract features
        features = self.feature_extractor.extract_features(email_data)
        
        # Prepare text for classification
        subject = email_data.get('subject', '')
        body = email_data.get('body_text', '') or email_data.get('body_preview', '')
        
        # Limit body length for model
        max_body_length = 500
        if len(body) > max_body_length:
            body = body[:max_body_length]
        
        text = f"{subject} {body}".strip()
        
        if not text:
            return False, 0.0, "Empty email content"
        
        # Use ML model if available
        if self.classifier:
            try:
                result = self._classify_with_model(text)
                is_spam, ml_confidence = result
                
                # Combine with rule-based features
                rule_score = self._rule_based_score(features)
                
                # Weighted combination (70% ML, 30% rules)
                combined_confidence = (ml_confidence * 0.7) + (rule_score * 0.3)
                
                reasoning = self._generate_reasoning(features, ml_confidence, rule_score)
                
                return is_spam, combined_confidence, reasoning
                
            except Exception as e:
                logger.error(f"Error in ML classification: {e}")
                # Fall back to rule-based
        
        # Rule-based classification
        rule_score = self._rule_based_score(features)
        is_spam = rule_score >= settings.spam_confidence_threshold
        reasoning = self._generate_reasoning(features, None, rule_score)
        
        return is_spam, rule_score, reasoning
    
    def _classify_with_model(self, text: str) -> Tuple[bool, float]:
        """Classify text using ML model.
        
        Args:
            text: Email text to classify
            
        Returns:
            Tuple of (is_spam, confidence)
        """
        if not self.classifier:
            return False, 0.0

        result = self.classifier(text)[0]
        
        label = result['label'].lower()
        score = result['score']
        
        # Different models may use different labels
        is_spam = label in ['spam', 'label_1', '1']
        
        # If model predicted ham, invert confidence
        if not is_spam:
            score = 1.0 - score
            is_spam = False
        
        return is_spam, score
    
    def _rule_based_score(self, features: Dict[str, Any]) -> float:
        """Calculate spam score using rule-based heuristics.
        
        Args:
            features: Extracted features
            
        Returns:
            Spam probability score (0.0 to 1.0)
        """
        score = 0.0
        
        # Spam keywords (high weight)
        spam_keyword_count = features.get('spam_keyword_count', 0)
        if spam_keyword_count > 0:
            score += min(spam_keyword_count * 0.15, 0.5)
        
        # Suspicious URLs
        suspicious_url_count = features.get('suspicious_url_count', 0)
        if suspicious_url_count > 0:
            score += min(suspicious_url_count * 0.2, 0.3)
        
        # IP address URLs
        if features.get('ip_address_url_count', 0) > 0:
            score += 0.2
        
        # Suspicious sender TLD
        if features.get('sender_suspicious_tld', False):
            score += 0.15
        
        # All caps subject
        if features.get('subject_uppercase_ratio', 0) > 0.7:
            score += 0.1
        
        # Multiple exclamation marks
        if features.get('multiple_exclamation', False):
            score += 0.1
        
        # Many URLs
        url_count = features.get('url_count', 0)
        if url_count > 5:
            score += 0.15
        
        # All caps words
        all_caps_count = features.get('all_caps_word_count', 0)
        if all_caps_count > 3:
            score += 0.1
        
        # Repeated characters
        if features.get('has_repeated_chars', False):
            score += 0.05
        
        # Normalize to 0-1 range
        score = min(score, 1.0)
        
        return score
    
    def _generate_reasoning(
        self,
        features: Dict[str, Any],
        ml_confidence: float = None,
        rule_score: float = None
    ) -> str:
        """Generate human-readable reasoning for classification.
        
        Args:
            features: Extracted features
            ml_confidence: ML model confidence (if available)
            rule_score: Rule-based score
            
        Returns:
            Reasoning string
        """
        reasons = []
        
        if ml_confidence is not None:
            reasons.append(f"ML model confidence: {ml_confidence:.2%}")
        
        if rule_score is not None:
            reasons.append(f"Rule-based score: {rule_score:.2%}")
        
        # Add specific reasons
        spam_keywords = features.get('spam_keywords_found', [])
        if spam_keywords:
            reasons.append(f"Contains spam keywords: {', '.join(spam_keywords[:3])}")
        
        if features.get('suspicious_url_count', 0) > 0:
            reasons.append(f"Contains {features['suspicious_url_count']} suspicious URL(s)")
        
        if features.get('ip_address_url_count', 0) > 0:
            reasons.append("Contains IP address URL(s)")
        
        if features.get('sender_suspicious_tld', False):
            reasons.append(f"Suspicious sender domain: {features.get('sender_domain', '')}")
        
        if features.get('subject_uppercase_ratio', 0) > 0.7:
            reasons.append("Subject is mostly uppercase")
        
        if features.get('multiple_exclamation', False):
            reasons.append("Multiple exclamation marks")
        
        if not reasons:
            reasons.append("No strong spam indicators found")
        
        return "; ".join(reasons)
    
    def batch_classify(self, emails: list) -> list:
        """Classify multiple emails in batch.
        
        Args:
            emails: List of email dictionaries
            
        Returns:
            List of (is_spam, confidence, reasoning) tuples
        """
        results = []
        
        for email in emails:
            result = self.classify_email(email)
            results.append(result)
        
        return results
