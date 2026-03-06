"""Interactive setup script for Gmail API credentials."""
import os
import sys
import json
from pathlib import Path

def print_banner():
    """Print setup banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║          🔐 Gmail API Setup - AI Email Cleaner          ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)


def main():
    """Interactive Gmail API setup."""
    print_banner()
    
    print("\nThis script will help you set up Gmail API access for the AI Email Cleaner.\n")
    
    print("📋 Prerequisites:")
    print("   1. A Google Cloud Project")
    print("   2. Gmail API enabled")
    print("   3. OAuth 2.0 credentials (Desktop app type)")
    print()
    
    # Check if credentials already exist
    creds_path = "credentials/gmail_credentials.json"
    
    if os.path.exists(creds_path):
        print(f"⚠️  Credentials file already exists at: {creds_path}")
        response = input("Do you want to replace it? (y/n): ").strip().lower()
        if response != 'y':
            print("Setup cancelled.")
            return
    
    print("\n" + "="*60)
    print("STEP 1: Create Google Cloud Project")
    print("="*60)
    print()
    print("1. Go to: https://console.cloud.google.com/")
    print("2. Create a new project or select an existing one")
    print("3. Note your Project ID")
    print()
    
    input("Press Enter when you've completed Step 1...")
    
    print("\n" + "="*60)
    print("STEP 2: Enable Gmail API")
    print("="*60)
    print()
    print("1. Go to: https://console.cloud.google.com/apis/library")
    print("2. Search for 'Gmail API'")
    print("3. Click on it and click 'ENABLE'")
    print()
    
    input("Press Enter when you've completed Step 2...")
    
    print("\n" + "="*60)
    print("STEP 3: Create OAuth 2.0 Credentials")
    print("="*60)
    print()
    print("1. Go to: https://console.cloud.google.com/apis/credentials")
    print("2. Click 'CREATE CREDENTIALS' → 'OAuth client ID'")
    print("3. If prompted, configure the OAuth consent screen:")
    print("   - User Type: External")
    print("   - Add your email as a test user")
    print("   - Scopes: Add Gmail API scopes")
    print("4. For Application type, select: 'Desktop app'")
    print("5. Give it a name (e.g., 'AI Email Cleaner')")
    print("6. Click 'CREATE'")
    print("7. Download the JSON file")
    print()
    
    input("Press Enter when you've downloaded the credentials JSON file...")
    
    print("\n" + "="*60)
    print("STEP 4: Provide Credentials File")
    print("="*60)
    print()
    
    while True:
        json_path = input("Enter the path to your downloaded credentials JSON file: ").strip()
        json_path = json_path.strip('"\'')  # Remove quotes if present
        
        if not os.path.exists(json_path):
            print(f"❌ File not found: {json_path}")
            print("Please check the path and try again.")
            continue
        
        # Validate JSON
        try:
            with open(json_path, 'r') as f:
                creds_data = json.load(f)
            
            # Check if it's the right type of credentials
            if 'installed' not in creds_data and 'web' not in creds_data:
                print("❌ This doesn't appear to be a valid OAuth 2.0 credentials file.")
                print("Please make sure you downloaded the correct file.")
                continue
            
            # Copy to credentials directory
            os.makedirs('credentials', exist_ok=True)
            
            with open(creds_path, 'w') as f:
                json.dump(creds_data, f, indent=2)
            
            print(f"\n✅ Credentials saved to: {creds_path}")
            break
            
        except json.JSONDecodeError:
            print("❌ Invalid JSON file. Please check the file and try again.")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "="*60)
    print("STEP 5: (Optional) Set up Google Cloud Pub/Sub for Push Notifications")
    print("="*60)
    print()
    print("For real-time email notifications, you can set up Pub/Sub:")
    print()
    print("1. Go to: https://console.cloud.google.com/cloudpubsub")
    print("2. Create a new topic (e.g., 'gmail-notifications')")
    print("3. Grant Gmail permission to publish to this topic:")
    print("   - Add 'gmail-api-push@system.gserviceaccount.com' as a publisher")
    print("4. Note your topic name: projects/{your-project-id}/topics/{topic-name}")
    print()
    print("You can configure this later when running the application.")
    print()
    
    print("\n" + "="*60)
    print("✅ Setup Complete!")
    print("="*60)
    print()
    print("Next steps:")
    print("1. Copy .env.example to .env and configure your settings")
    print("2. Update GMAIL_USER_EMAIL in .env with your Gmail address")
    print("3. Run: python main.py")
    print()
    print("The first time you run the application, you'll be prompted to")
    print("authorize access to your Gmail account in your web browser.")
    print()
    print("For more information, see README.md")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
