"""Email client package."""
from src.email_client.gmail_client import GmailClient
from src.email_client.email_parser import EmailParser

__all__ = ['GmailClient', 'EmailParser']
