"""FastAPI application for monitoring dashboard."""
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
import os

from config.settings import settings
from config.logging_config import get_logger
from src.database import db, Email, SpamLog, AgentActivity
from sqlalchemy import func, desc

logger = get_logger(__name__)

app = FastAPI(
    title="AI Email Cleaner Dashboard",
    description="Real-time monitoring dashboard for AI Email Cleaner",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the dashboard HTML."""
    dashboard_path = os.path.join(static_dir, "dashboard.html")
    
    if os.path.exists(dashboard_path):
        with open(dashboard_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    else:
        return HTMLResponse(content="<h1>Dashboard not found</h1><p>Please create static/dashboard.html</p>")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    db_healthy = db.health_check()
    
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "version": "1.0.0"
    }


@app.get("/api/statistics")
async def get_statistics():
    """Get system statistics."""
    try:
        with db.get_session() as session:
            # Email statistics
            total_emails = session.query(func.count(Email.id)).scalar() or 0
            spam_emails = session.query(func.count(Email.id)).filter(
                Email.is_spam == True
            ).scalar() or 0
            deleted_emails = session.query(func.count(Email.id)).filter(
                Email.action_taken == 'deleted'
            ).scalar() or 0
            
            # Agent activity statistics
            total_activities = session.query(func.count(AgentActivity.id)).scalar() or 0
            successful_activities = session.query(func.count(AgentActivity.id)).filter(
                AgentActivity.status == 'success'
            ).scalar() or 0
            failed_activities = session.query(func.count(AgentActivity.id)).filter(
                AgentActivity.status == 'failure'
            ).scalar() or 0
            
            # Average confidence score
            avg_confidence = session.query(func.avg(SpamLog.confidence_score)).scalar() or 0.0
            
            return {
                "emails": {
                    "total": total_emails,
                    "spam": spam_emails,
                    "deleted": deleted_emails,
                    "spam_rate": (spam_emails / total_emails * 100) if total_emails > 0 else 0
                },
                "activities": {
                    "total": total_activities,
                    "successful": successful_activities,
                    "failed": failed_activities,
                    "success_rate": (successful_activities / total_activities * 100) if total_activities > 0 else 0
                },
                "classification": {
                    "average_confidence": float(avg_confidence)
                }
            }
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/recent-emails")
async def get_recent_emails(limit: int = 20):
    """Get recent emails."""
    try:
        with db.get_session() as session:
            emails = session.query(Email).order_by(
                desc(Email.received_date)
            ).limit(limit).all()
            
            return {
                "emails": [
                    {
                        "id": email.id,
                        "sender": email.sender,
                        "subject": email.subject,
                        "received_date": email.received_date.isoformat() if email.received_date else None,
                        "is_spam": email.is_spam,
                        "spam_confidence": email.spam_confidence,
                        "action_taken": email.action_taken,
                        "deleted_at": email.deleted_at.isoformat() if email.deleted_at else None
                    }
                    for email in emails
                ]
            }
    except Exception as e:
        logger.error(f"Error getting recent emails: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/agent-activity")
async def get_agent_activity(limit: int = 50):
    """Get recent agent activity."""
    try:
        with db.get_session() as session:
            activities = session.query(AgentActivity).order_by(
                desc(AgentActivity.created_at)
            ).limit(limit).all()
            
            return {
                "activities": [
                    {
                        "id": activity.id,
                        "agent_name": activity.agent_name,
                        "agent_type": activity.agent_type,
                        "activity_type": activity.activity_type,
                        "status": activity.status,
                        "execution_time_ms": activity.execution_time_ms,
                        "created_at": activity.created_at.isoformat() if activity.created_at else None,
                        "error_message": activity.error_message
                    }
                    for activity in activities
                ]
            }
    except Exception as e:
        logger.error(f"Error getting agent activity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/settings")
async def get_settings():
    """Get current system settings."""
    return {
        "spam_confidence_threshold": settings.spam_confidence_threshold,
        "dry_run_mode": settings.dry_run_mode,
        "enable_auto_delete": settings.enable_auto_delete,
        "max_deletions_per_hour": settings.max_deletions_per_hour,
        "email_check_interval": settings.email_check_interval
    }


@app.post("/api/webhook/gmail")
async def gmail_webhook(request: Request):
    """Webhook endpoint for Gmail Push Notifications.
    
    This endpoint receives notifications from Google Cloud Pub/Sub
    when new emails arrive.
    """
    try:
        # Parse notification data
        notification_data = await request.json()
        
        logger.info(f"Received Gmail push notification: {notification_data}")
        
        # TODO: Process notification through coordinator
        # This would be connected to the coordinator agent
        
        return {"status": "received"}
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    logger.info("API server starting up")
    
    # Ensure database is initialized
    try:
        db.create_tables()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("API server shutting down")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload
    )
