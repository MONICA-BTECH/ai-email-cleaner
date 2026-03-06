"""Configuration management using Pydantic settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Gmail API Configuration
    gmail_credentials_path: str = Field(
        default="credentials/gmail_credentials.json",
        description="Path to Gmail API credentials JSON file"
    )
    gmail_token_path: str = Field(
        default="credentials/token.json",
        description="Path to store OAuth2 token"
    )
    gmail_user_email: str = Field(
        ...,
        description="Gmail address to monitor"
    )
    
    # AI Model Configuration
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key for LangChain agents"
    )
    huggingface_token: Optional[str] = Field(
        default=None,
        description="HuggingFace token for model downloads"
    )
    spam_confidence_threshold: float = Field(
        default=0.90,
        ge=0.0,
        le=1.0,
        description="Minimum confidence score to classify as spam"
    )
    
    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./data/email_cleaner.db",
        description="Database connection URL"
    )
    
    # Redis Configuration
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    use_redis: bool = Field(
        default=False,
        description="Enable Redis for task queue"
    )
    
    # Application Settings
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )
    log_file: str = Field(
        default="logs/email_cleaner.log",
        description="Path to log file"
    )
    max_emails_per_batch: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Maximum emails to process in one batch"
    )
    email_check_interval: int = Field(
        default=30,
        ge=5,
        le=3600,
        description="Seconds between email checks (fallback when IDLE not available)"
    )
    
    # API Server
    api_host: str = Field(
        default="0.0.0.0",
        description="API server host"
    )
    api_port: int = Field(
        default=8000,
        ge=1024,
        le=65535,
        description="API server port"
    )
    api_reload: bool = Field(
        default=False,
        description="Enable auto-reload for development"
    )
    
    # Safety Settings
    dry_run_mode: bool = Field(
        default=True,
        description="Preview deletions without executing"
    )
    enable_auto_delete: bool = Field(
        default=False,
        description="Master switch to enable automatic deletion"
    )
    max_deletions_per_hour: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Maximum emails to delete per hour"
    )
    
    # Agent Configuration
    agent_timeout: int = Field(
        default=300,
        ge=30,
        le=3600,
        description="Agent task timeout in seconds"
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum retry attempts for failed operations"
    )
    
    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()
    
    def ensure_directories(self):
        """Create necessary directories if they don't exist."""
        directories = [
            os.path.dirname(self.gmail_credentials_path),
            os.path.dirname(self.gmail_token_path),
            os.path.dirname(self.log_file),
            "data",
            "models",
        ]
        for directory in directories:
            if directory:
                os.makedirs(directory, exist_ok=True)


# Global settings instance
settings = Settings()
