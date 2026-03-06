"""Base agent class for all agents."""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime
import time

from config.logging_config import get_logger
from src.database import db, AgentActivity

logger = get_logger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the system."""
    
    def __init__(self, name: str, agent_type: str):
        """Initialize base agent.
        
        Args:
            name: Agent name
            agent_type: Agent type (monitor, classifier, action, coordinator)
        """
        self.name = name
        self.agent_type = agent_type
        self.logger = get_logger(f"agent.{name}")
        self.is_running = False
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Execute agent's main task.
        
        Returns:
            Task result
        """
        pass
    
    def log_activity(
        self,
        activity_type: str,
        status: str,
        email_message_id: Optional[str] = None,
        details: Optional[Dict] = None,
        error_message: Optional[str] = None,
        execution_time_ms: Optional[int] = None
    ):
        """Log agent activity to database.
        
        Args:
            activity_type: Type of activity
            status: Activity status (success, failure, pending)
            email_message_id: Related email message ID
            details: Additional details
            error_message: Error message if failed
            execution_time_ms: Execution time in milliseconds
        """
        try:
            with db.get_session() as session:
                activity = AgentActivity(
                    agent_name=self.name,
                    agent_type=self.agent_type,
                    activity_type=activity_type,
                    status=status,
                    email_message_id=email_message_id,
                    details=details,
                    error_message=error_message,
                    execution_time_ms=execution_time_ms,
                    completed_at=datetime.now() if status != 'pending' else None
                )
                session.add(activity)
                session.commit()
        except Exception as e:
            self.logger.error(f"Error logging activity: {e}")
    
    def execute_with_logging(self, *args, **kwargs) -> Any:
        """Execute task with automatic activity logging.
        
        Returns:
            Task result
        """
        start_time = time.time()
        activity_type = kwargs.pop('activity_type', 'execute')
        email_message_id = kwargs.pop('email_message_id', None)
        
        try:
            self.logger.info(f"Starting {activity_type}")
            result = self.execute(*args, **kwargs)
            
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            self.log_activity(
                activity_type=activity_type,
                status='success',
                email_message_id=email_message_id,
                execution_time_ms=execution_time_ms
            )
            
            self.logger.info(f"Completed {activity_type} in {execution_time_ms}ms")
            return result
            
        except Exception as e:
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            self.log_activity(
                activity_type=activity_type,
                status='failure',
                email_message_id=email_message_id,
                error_message=str(e),
                execution_time_ms=execution_time_ms
            )
            
            self.logger.error(f"Failed {activity_type}: {e}")
            raise
    
    def start(self):
        """Start the agent."""
        self.is_running = True
        self.logger.info(f"{self.name} started")
    
    def stop(self):
        """Stop the agent."""
        self.is_running = False
        self.logger.info(f"{self.name} stopped")
    
    def __repr__(self):
        return f"<{self.__class__.__name__}(name='{self.name}', type='{self.agent_type}')>"
