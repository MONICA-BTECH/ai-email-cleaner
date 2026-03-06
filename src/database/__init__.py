"""Database package."""
from src.database.database import db, init_database, get_db_session
from src.database.models import Email, SpamLog, AgentActivity, SystemMetrics

__all__ = ['db', 'init_database', 'get_db_session', 'Email', 'SpamLog', 'AgentActivity', 'SystemMetrics']
