"""Database models for email tracking and logging."""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()


class Email(Base):
    """Email metadata and processing status."""
    
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(String(255), unique=True, nullable=False, index=True)
    gmail_id = Column(String(255), unique=True, nullable=False)
    thread_id = Column(String(255), nullable=True)
    
    # Email content
    sender = Column(String(255), nullable=False, index=True)
    subject = Column(Text, nullable=True)
    received_date = Column(DateTime, nullable=False, index=True)
    body_preview = Column(Text, nullable=True)
    
    # Processing status
    processed_at = Column(DateTime, default=func.now(), nullable=False)
    is_spam = Column(Boolean, default=False, nullable=False, index=True)
    spam_confidence = Column(Float, default=0.0, nullable=False)
    classification_reason = Column(Text, nullable=True)
    
    # Action taken
    action_taken = Column(String(50), nullable=True)  # 'deleted', 'kept', 'pending'
    deleted_at = Column(DateTime, nullable=True)
    
    # Metadata
    features = Column(JSON, nullable=True)  # Store extracted features
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Email(id={self.id}, sender='{self.sender}', subject='{self.subject[:30]}...', is_spam={self.is_spam})>"


class SpamLog(Base):
    """Detailed log of spam detection decisions."""
    
    __tablename__ = "spam_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email_message_id = Column(String(255), nullable=False, index=True)
    
    # Classification details
    model_name = Column(String(100), nullable=False)
    confidence_score = Column(Float, nullable=False)
    prediction = Column(String(20), nullable=False)  # 'spam', 'ham'
    
    # Feature analysis
    features_used = Column(JSON, nullable=True)
    feature_importance = Column(JSON, nullable=True)
    
    # Agent information
    agent_name = Column(String(100), nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Reasoning
    reasoning = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<SpamLog(id={self.id}, email='{self.email_message_id}', prediction='{self.prediction}', confidence={self.confidence_score:.2f})>"


class AgentActivity(Base):
    """Track agent actions and performance."""
    
    __tablename__ = "agent_activities"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Agent information
    agent_name = Column(String(100), nullable=False, index=True)
    agent_type = Column(String(50), nullable=False)  # 'monitor', 'classifier', 'action', 'coordinator'
    
    # Activity details
    activity_type = Column(String(50), nullable=False)  # 'email_fetched', 'classification', 'deletion', etc.
    status = Column(String(20), nullable=False)  # 'success', 'failure', 'pending'
    
    # Related data
    email_message_id = Column(String(255), nullable=True, index=True)
    details = Column(JSON, nullable=True)
    
    # Performance metrics
    execution_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    started_at = Column(DateTime, default=func.now(), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<AgentActivity(id={self.id}, agent='{self.agent_name}', type='{self.activity_type}', status='{self.status}')>"


class SystemMetrics(Base):
    """System-wide metrics and statistics."""
    
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Metrics
    metric_name = Column(String(100), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(50), nullable=True)
    
    # Context
    context = Column(JSON, nullable=True)
    
    # Timestamp
    recorded_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    def __repr__(self):
        return f"<SystemMetrics(metric='{self.metric_name}', value={self.metric_value}, unit='{self.metric_unit}')>"
