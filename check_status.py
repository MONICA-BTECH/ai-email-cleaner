"""Diagnostic script to check AI Email Cleaner status."""
import os
import sys
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from src.database import db, Email, SpamLog, AgentActivity
from sqlalchemy import func, desc


def print_section(title):
    """Print a section header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def check_environment():
    """Check environment configuration."""
    print_section("ENVIRONMENT CONFIGURATION")
    
    print(f"✓ Gmail User: {settings.gmail_user_email}")
    print(f"✓ Spam Threshold: {settings.spam_confidence_threshold:.0%}")
    print(f"✓ Dry Run Mode: {'ENABLED' if settings.dry_run_mode else 'DISABLED'}")
    print(f"✓ Auto Delete: {'ENABLED' if settings.enable_auto_delete else 'DISABLED'}")
    print(f"✓ Max Deletions/Hour: {settings.max_deletions_per_hour}")
    print(f"✓ Check Interval: {settings.email_check_interval}s")
    
    if settings.dry_run_mode:
        print("\n⚠️  DRY RUN MODE: Emails will NOT be deleted")
    
    if not settings.enable_auto_delete:
        print("⚠️  AUTO DELETE DISABLED: Emails will NOT be deleted")


def check_database():
    """Check database connectivity and contents."""
    print_section("DATABASE STATUS")
    
    try:
        # Check database file
        db_path = os.path.join(settings.data_dir, 'email_cleaner.db')
        if os.path.exists(db_path):
            size_mb = os.path.getsize(db_path) / (1024 * 1024)
            print(f"✓ Database file exists: {db_path}")
            print(f"✓ Database size: {size_mb:.2f} MB")
        else:
            print(f"✗ Database file not found: {db_path}")
            return False
        
        # Check database connection
        if db.health_check():
            print("✓ Database connection: HEALTHY")
        else:
            print("✗ Database connection: FAILED")
            return False
        
        # Get statistics
        with db.get_session() as session:
            total_emails = session.query(func.count(Email.id)).scalar() or 0
            spam_emails = session.query(func.count(Email.id)).filter(
                Email.is_spam == True
            ).scalar() or 0
            deleted_emails = session.query(func.count(Email.id)).filter(
                Email.action_taken == 'deleted'
            ).scalar() or 0
            total_activities = session.query(func.count(AgentActivity.id)).scalar() or 0
            
            print(f"\n📊 Database Statistics:")
            print(f"   Total Emails: {total_emails}")
            print(f"   Spam Emails: {spam_emails}")
            print(f"   Deleted Emails: {deleted_emails}")
            print(f"   Agent Activities: {total_activities}")
            
            if total_emails == 0:
                print("\n⚠️  No emails in database - system may not have processed any emails yet")
            
            return True
            
    except Exception as e:
        print(f"✗ Database error: {e}")
        return False


def check_recent_activity():
    """Check recent agent activity."""
    print_section("RECENT ACTIVITY")
    
    try:
        with db.get_session() as session:
            # Get recent emails
            recent_emails = session.query(Email).order_by(
                desc(Email.received_date)
            ).limit(5).all()
            
            if recent_emails:
                print("\n📧 Last 5 Emails Processed:")
                for email in recent_emails:
                    status = "SPAM" if email.is_spam else "SAFE"
                    action = f" [{email.action_taken.upper()}]" if email.action_taken else ""
                    print(f"   • {email.sender[:40]:<40} | {status}{action}")
                    print(f"     Subject: {email.subject[:50] if email.subject else '(No subject)'}")
                    print(f"     Received: {email.received_date}")
                    print()
            else:
                print("⚠️  No emails found in database")
            
            # Get recent agent activity
            recent_activities = session.query(AgentActivity).order_by(
                desc(AgentActivity.created_at)
            ).limit(5).all()
            
            if recent_activities:
                print("\n⚡ Last 5 Agent Activities:")
                for activity in recent_activities:
                    status_icon = "✓" if activity.status == "success" else "✗"
                    print(f"   {status_icon} {activity.agent_name} - {activity.activity_type}")
                    print(f"     Status: {activity.status} | Time: {activity.execution_time_ms}ms")
                    print(f"     Created: {activity.created_at}")
                    if activity.error_message:
                        print(f"     Error: {activity.error_message}")
                    print()
            else:
                print("⚠️  No agent activity found in database")
            
            # Check for recent activity (last 5 minutes)
            five_min_ago = datetime.now() - timedelta(minutes=5)
            recent_count = session.query(func.count(AgentActivity.id)).filter(
                AgentActivity.created_at >= five_min_ago
            ).scalar() or 0
            
            if recent_count > 0:
                print(f"✓ System is ACTIVE: {recent_count} activities in last 5 minutes")
            else:
                print("⚠️  No recent activity in last 5 minutes - system may not be running")
                
    except Exception as e:
        print(f"✗ Error checking activity: {e}")


def check_logs():
    """Check log files."""
    print_section("LOG FILES")
    
    log_file = os.path.join(settings.logs_dir, 'email_cleaner.log')
    
    if os.path.exists(log_file):
        size_kb = os.path.getsize(log_file) / 1024
        print(f"✓ Log file exists: {log_file}")
        print(f"✓ Log file size: {size_kb:.2f} KB")
        
        # Read last 20 lines
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                last_lines = lines[-20:] if len(lines) > 20 else lines
                
            print(f"\n📝 Last {len(last_lines)} log entries:")
            for line in last_lines:
                print(f"   {line.rstrip()}")
                
        except Exception as e:
            print(f"⚠️  Could not read log file: {e}")
    else:
        print(f"⚠️  Log file not found: {log_file}")


def check_credentials():
    """Check Gmail credentials."""
    print_section("GMAIL CREDENTIALS")
    
    creds_file = os.path.join(settings.credentials_dir, 'credentials.json')
    token_pickle = os.path.join(settings.credentials_dir, 'token.pickle')
    token_json = os.path.join(settings.credentials_dir, 'token.json')
    
    if os.path.exists(creds_file):
        print(f"✓ Credentials file exists: {creds_file}")
    else:
        print(f"✗ Credentials file missing: {creds_file}")
        print("   Run: python setup_gmail.py")
    
    if os.path.exists(token_pickle):
        print(f"✓ Token file exists: {token_pickle}")
    elif os.path.exists(token_json):
        print(f"✓ Token file exists: {token_json}")
    else:
        print(f"⚠️  No token file found - authentication may be required")
        print("   Run: python setup_gmail.py")


def main():
    """Run all diagnostic checks."""
    print("\n" + "="*60)
    print("  AI EMAIL CLEANER - DIAGNOSTIC REPORT")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("="*60)
    
    check_environment()
    check_credentials()
    db_ok = check_database()
    
    if db_ok:
        check_recent_activity()
    
    check_logs()
    
    print_section("SUMMARY")
    print("\n✓ Diagnostic check complete!")
    print("\nNext steps:")
    print("1. If no emails in database: Run 'python main.py' to start processing")
    print("2. If no recent activity: Make sure main.py is running")
    print("3. If dashboard not updating: Check that uvicorn is running")
    print("4. Check logs above for any errors")
    print("\nTo start the system:")
    print("  Terminal 1: python main.py")
    print("  Terminal 2: uvicorn src.api.main:app --reload")
    print()


if __name__ == "__main__":
    main()
