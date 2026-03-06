"""Agents package."""
from src.agents.base_agent import BaseAgent
from src.agents.email_monitor_agent import EmailMonitorAgent
from src.agents.spam_classifier_agent import SpamClassifierAgent
from src.agents.action_agent import ActionAgent
from src.agents.coordinator_agent import CoordinatorAgent

__all__ = [
    'BaseAgent',
    'EmailMonitorAgent',
    'SpamClassifierAgent',
    'ActionAgent',
    'CoordinatorAgent'
]
