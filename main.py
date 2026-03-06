"""Main application entry point for AI Email Cleaner."""
import os
# Disable TensorFlow to avoid numpy compatibility issues
os.environ['TRANSFORMERS_NO_TF'] = '1'

import sys
import signal
import time
from typing import Optional
import argparse

from config import settings, setup_logging, get_logger
from src.database import init_database
from src.agents import CoordinatorAgent

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Global coordinator instance
coordinator: Optional[CoordinatorAgent] = None


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    logger.info("Received shutdown signal")
    if coordinator:
        coordinator.stop()
    sys.exit(0)


def main():
    """Main application entry point."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='AI Email Cleaner - Multi-Agent System')
    parser.add_argument(
        '--setup',
        action='store_true',
        help='Run initial setup (Gmail API credentials)'
    )
    parser.add_argument(
        '--check-once',
        action='store_true',
        help='Check emails once and exit (no continuous monitoring)'
    )
    parser.add_argument(
        '--pubsub-topic',
        type=str,
        help='Google Cloud Pub/Sub topic for push notifications (format: projects/{project-id}/topics/{topic-name})'
    )
    parser.add_argument(
        '--poll-interval',
        type=int,
        default=settings.email_check_interval,
        help='Polling interval in seconds (fallback when push notifications not available)'
    )
    
    args = parser.parse_args()
    
    # Display banner
    print_banner()
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Ensure directories exist
        settings.ensure_directories()
        
        # Initialize database
        logger.info("Initializing database...")
        init_database()
        
        # Initialize coordinator
        global coordinator
        logger.info("Initializing coordinator agent...")
        coordinator = CoordinatorAgent()
        
        # Display current settings
        display_settings()
        
        # Check-once mode
        if args.check_once:
            logger.info("Running in check-once mode")
            result = coordinator.execute()
            logger.info(f"Check complete: {result}")
            return
        
        # Setup push notifications if topic provided
        if args.pubsub_topic:
            logger.info(f"Setting up Gmail Push Notifications with topic: {args.pubsub_topic}")
            success = coordinator.setup_push_notifications(args.pubsub_topic)
            
            if success:
                logger.info("✓ Push notifications enabled successfully!")
                logger.info("The system will now receive real-time notifications when new emails arrive.")
                logger.info("Note: You need to have a webhook endpoint configured to receive notifications.")
                logger.info("      Run the API server with: uvicorn src.api.main:app --host 0.0.0.0 --port 8000")
            else:
                logger.error("✗ Failed to setup push notifications")
                logger.info("Falling back to polling mode...")
        
        # Start monitoring loop
        logger.info("Starting email monitoring...")
        logger.info(f"Polling interval: {args.poll_interval} seconds")
        logger.info("Press Ctrl+C to stop")
        
        coordinator.start()
        
        # Main monitoring loop
        while coordinator.is_running:
            try:
                # Check for new emails
                result = coordinator.execute()
                
                if result['status'] == 'success':
                    emails_processed = result.get('emails_processed', 0)
                    if emails_processed > 0:
                        logger.info(f"Processed {emails_processed} emails")
                
                # Wait before next check
                time.sleep(args.poll_interval)
                
            except KeyboardInterrupt:
                logger.info("Received keyboard interrupt")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(args.poll_interval)
        
        logger.info("Email monitoring stopped")
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


def print_banner():
    """Print application banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║          🤖 AI Email Cleaner - Multi-Agent System       ║
    ║                                                          ║
    ║          Real-time spam detection and removal           ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)


def display_settings():
    """Display current settings."""
    print("\n📋 Current Settings:")
    print(f"   Email: {settings.gmail_user_email}")
    print(f"   Spam Threshold: {settings.spam_confidence_threshold:.0%}")
    print(f"   Dry Run Mode: {'✓ ENABLED' if settings.dry_run_mode else '✗ DISABLED'}")
    print(f"   Auto Delete: {'✓ ENABLED' if settings.enable_auto_delete else '✗ DISABLED'}")
    print(f"   Max Deletions/Hour: {settings.max_deletions_per_hour}")
    
    if settings.dry_run_mode:
        print("\n⚠️  DRY RUN MODE: Emails will NOT be deleted")
        print("   Set DRY_RUN_MODE=false in .env to enable deletion")
    
    if not settings.enable_auto_delete:
        print("\n⚠️  AUTO DELETE DISABLED: Emails will NOT be deleted")
        print("   Set ENABLE_AUTO_DELETE=true in .env to enable deletion")
    
    print()


if __name__ == "__main__":
    main()
