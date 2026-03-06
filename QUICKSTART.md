"""Quick start guide for AI Email Cleaner."""

# AI Email Cleaner - Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### Step 1: Install Dependencies

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install requirements
pip install -r requirements.txt
```

### Step 2: Configure Gmail API

```bash
# Run the interactive setup
python setup_gmail.py
```

Follow the prompts to:
1. Create a Google Cloud Project
2. Enable Gmail API
3. Download OAuth2 credentials
4. Save credentials to the project

### Step 3: Configure Environment

1. Copy `.env.example` to `.env`
2. Edit `.env` and set:
   - `GMAIL_USER_EMAIL=your-email@gmail.com`
   - Keep `DRY_RUN_MODE=true` for testing
   - Keep `ENABLE_AUTO_DELETE=false` initially

### Step 4: Verify Setup

```bash
python verify_setup.py
```

This will check:
- Environment configuration
- Database connection
- Gmail API access
- ML model loading

### Step 5: Run the Application

```bash
# Start the email cleaner
python main.py

# In another terminal, start the dashboard
uvicorn src.api.main:app --reload
```

Open http://localhost:8000 in your browser to see the dashboard.

## 🔧 Configuration Options

### Safety Mode (Recommended for First Run)

Keep these settings while testing:
```
DRY_RUN_MODE=true
ENABLE_AUTO_DELETE=false
```

This will:
- Show what would be deleted without actually deleting
- Log all actions for review

### Production Mode

When ready for real deletion:
```
DRY_RUN_MODE=false
ENABLE_AUTO_DELETE=true
SPAM_CONFIDENCE_THRESHOLD=0.90
```

### Gmail Push Notifications (Advanced)

For real-time notifications:

1. Set up Google Cloud Pub/Sub topic
2. Run with topic parameter:
```bash
python main.py --pubsub-topic projects/YOUR_PROJECT_ID/topics/gmail-notifications
```

## 📊 Monitoring

Access the dashboard at http://localhost:8000 to see:
- Total emails processed
- Spam detection rate
- Recent emails
- Agent activity
- Real-time statistics

## 🛠️ Troubleshooting

### "Credentials not found"
Run `python setup_gmail.py` to set up Gmail API access

### "Database error"
Delete `data/email_cleaner.db` and restart

### "Model loading error"
First run downloads the ML model. Wait for it to complete.

### "Rate limit exceeded"
Adjust `MAX_DELETIONS_PER_HOUR` in `.env`

## 📚 More Information

See README.md for complete documentation.
