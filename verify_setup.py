"""Verification script to test the setup."""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings, setup_logging, get_logger
from src.database import init_database, db
from src.email_client import GmailClient
from src.ml import SpamClassifier

setup_logging()
logger = get_logger(__name__)


def print_header(text):
    """Print a formatted header."""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)


def check_environment():
    """Check environment configuration."""
    print_header("Checking Environment Configuration")
    
    checks = {
        "Gmail User Email": settings.gmail_user_email,
        "Gmail Credentials Path": settings.gmail_credentials_path,
        "Database URL": settings.database_url,
        "Log Level": settings.log_level,
        "Spam Threshold": f"{settings.spam_confidence_threshold:.0%}",
        "Dry Run Mode": "✓ Enabled" if settings.dry_run_mode else "✗ Disabled",
        "Auto Delete": "✓ Enabled" if settings.enable_auto_delete else "✗ Disabled",
    }
    
    for key, value in checks.items():
        print(f"  {key}: {value}")
    
    # Check if credentials file exists
    if os.path.exists(settings.gmail_credentials_path):
        print(f"\n  ✅ Gmail credentials file found")
    else:
        print(f"\n  ❌ Gmail credentials file NOT found at: {settings.gmail_credentials_path}")
        print(f"     Run: python setup_gmail.py")
        return False
    
    return True


def check_database():
    """Check database connection."""
    print_header("Checking Database")
    
    try:
        init_database()
        
        if db.health_check():
            print("  ✅ Database connection successful")
            
            # Check tables
            with db.get_session() as session:
                from src.database.models import Email, SpamLog, AgentActivity
                
                email_count = session.query(Email).count()
                spam_log_count = session.query(SpamLog).count()
                activity_count = session.query(AgentActivity).count()
                
                print(f"  📊 Database Statistics:")
                print(f"     Emails: {email_count}")
                print(f"     Spam Logs: {spam_log_count}")
                print(f"     Agent Activities: {activity_count}")
            
            return True
        else:
            print("  ❌ Database health check failed")
            return False
            
    except Exception as e:
        print(f"  ❌ Database error: {e}")
        return False


def check_gmail_api():
    """Check Gmail API connection."""
    print_header("Checking Gmail API")
    
    try:
        print("  Attempting to connect to Gmail API...")
        print("  (You may be prompted to authorize in your browser)")
        
        client = GmailClient()
        print("  ✅ Gmail API connection successful")
        
        # Try to fetch a few messages
        print("\n  Fetching recent messages...")
        messages = client.get_unread_messages(max_results=5)
        print(f"  ✅ Found {len(messages)} unread messages")
        
        return True
        
    except FileNotFoundError as e:
        print(f"  ❌ Credentials file not found: {e}")
        print(f"     Run: python setup_gmail.py")
        return False
    except Exception as e:
        print(f"  ❌ Gmail API error: {e}")
        return False


def check_ml_model():
    """Check ML model loading."""
    print_header("Checking ML Model")
    
    try:
        print("  Loading spam classification model...")
        print("  (This may take a moment on first run)")
        
        classifier = SpamClassifier()
        print("  ✅ ML model loaded successfully")
        
        # Test classification
        print("\n  Testing classification...")
        test_email = {
            'subject': 'Test email',
            'body_text': 'This is a test email.',
            'sender_email': 'test@example.com',
            'sender': 'Test User <test@example.com>'
        }
        
        is_spam, confidence, reasoning = classifier.classify_email(test_email)
        print(f"  ✅ Classification test successful")
        print(f"     Result: {'SPAM' if is_spam else 'HAM'}")
        print(f"     Confidence: {confidence:.2%}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ ML model error: {e}")
        return False


def main():
    """Run all verification checks."""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║          🔍 AI Email Cleaner - Setup Verification       ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    results = {
        "Environment": check_environment(),
        "Database": check_database(),
        "Gmail API": check_gmail_api(),
        "ML Model": check_ml_model(),
    }
    
    print_header("Verification Summary")
    
    all_passed = True
    for check, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {check}: {status}")
        if not passed:
            all_passed = False
    
    print()
    
    if all_passed:
        print("  🎉 All checks passed! Your system is ready to use.")
        print()
        print("  To start the email cleaner:")
        print("    python main.py")
        print()
        print("  To start the monitoring dashboard:")
        print("    uvicorn src.api.main:app --reload")
        print()
    else:
        print("  ⚠️  Some checks failed. Please fix the issues above.")
        print()
        print("  For help, see README.md or check the logs.")
        print()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nVerification cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
