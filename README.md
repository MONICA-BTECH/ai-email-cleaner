# 🤖 AI Email Cleaner - Multi-Agent System

A production-ready, real-time multi-agent system that automatically detects and deletes spam emails from your Gmail account using AI classification and event-driven architecture.

## 🌟 Features

- **Real-Time Monitoring**: Instantly detects new emails using IMAP IDLE
- **AI-Powered Classification**: Uses transformer-based models for accurate spam detection
- **Multi-Agent Architecture**: Four specialized agents working together
- **Safe & Transparent**: High confidence threshold (90%+) with complete logging
- **Monitoring Dashboard**: Real-time web interface to track system activity
- **Production-Ready**: Includes error handling, retry logic, and database persistence

## 🏗️ Architecture

### Multi-Agent System

```
┌─────────────────────────────────────────────────────────────┐
│                    Coordinator Agent                         │
│              (Orchestrates entire workflow)                  │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│Email Monitor │   │Spam Classifier│   │Action Agent  │
│    Agent     │   │    Agent      │   │              │
│              │   │               │   │              │
│ - IMAP IDLE  │   │ - ML Model    │   │ - Delete     │
│ - Real-time  │   │ - Features    │   │ - Log        │
│ - Parse      │   │ - Confidence  │   │ - Safety     │
└──────────────┘   └──────────────┘   └──────────────┘
```

### Technology Stack

- **Python 3.10+**: Core language
- **CrewAI**: Multi-agent orchestration
- **LangChain**: Agent framework and LLM integration
- **Transformers (HuggingFace)**: Spam classification model
- **Gmail API**: Email access and manipulation
- **SQLite**: Local database for logging
- **FastAPI**: Monitoring dashboard API
- **Redis** (Optional): Task queue for async processing

## 📋 Prerequisites

1. **Python 3.10 or higher**
2. **Google Account** with Gmail
3. **Google Cloud Project** with Gmail API enabled
4. **OpenAI API Key** (for LangChain agents)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Navigate to project directory
cd d:\ai-email-cleaner

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
copy .env.example .env

# Edit .env file with your settings
notepad .env
```

**Required Configuration:**
- `GMAIL_USER_EMAIL`: Your Gmail address
- `OPENAI_API_KEY`: Your OpenAI API key
- `ENABLE_AUTO_DELETE`: Set to `true` when ready (starts as `false` for safety)

### 3. Setup Gmail API

```bash
# Run interactive setup script
python setup_gmail.py
```

This will:
1. Guide you through creating a Google Cloud Project
2. Enable Gmail API
3. Download OAuth2 credentials
4. Authenticate your account

### 4. Run the System

```bash
# Start the email cleaner
python main.py
```

### 5. Monitor Activity (Optional)

```bash
# In a new terminal, start the dashboard
uvicorn src.api.main:app --reload

# Open browser to http://localhost:8000/dashboard
```

## 📁 Project Structure

```
ai-email-cleaner/
├── config/
│   ├── settings.py              # Configuration management
│   └── logging_config.py        # Logging setup
├── credentials/                 # Gmail API credentials (gitignored)
├── data/                        # SQLite database (gitignored)
├── logs/                        # Application logs (gitignored)
├── src/
│   ├── agents/
│   │   ├── base_agent.py       # Base agent class
│   │   ├── coordinator_agent.py # Orchestration
│   │   ├── email_monitor_agent.py # Email monitoring
│   │   ├── spam_classifier_agent.py # AI classification
│   │   └── action_agent.py     # Email deletion
│   ├── api/
│   │   ├── main.py             # FastAPI app
│   │   └── routes/
│   │       └── dashboard.py    # Dashboard routes
│   ├── database/
│   │   ├── models.py           # SQLAlchemy models
│   │   └── database.py         # DB connection
│   ├── email_client/
│   │   ├── gmail_client.py     # Gmail API wrapper
│   │   └── email_parser.py     # Email parsing
│   ├── ml/
│   │   ├── spam_classifier.py  # ML model
│   │   └── feature_extractor.py # Feature engineering
│   └── processor/
│       ├── email_processor.py  # Main pipeline
│       └── task_queue.py       # Async queue
├── static/
│   └── dashboard.html          # Web dashboard
├── tests/                      # Unit & integration tests
├── main.py                     # Application entry point
├── setup_gmail.py              # Gmail setup script
├── requirements.txt            # Dependencies
├── .env.example                # Environment template
└── README.md                   # This file
```

## 🔒 Safety Features

1. **Dry Run Mode**: Test without deleting emails (`DRY_RUN_MODE=true`)
2. **High Confidence Threshold**: Only deletes emails with 90%+ spam probability
3. **Rate Limiting**: Maximum deletions per hour
4. **Complete Logging**: All actions logged to database
5. **Manual Override**: Dashboard allows manual review

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# View coverage report
start htmlcov/index.html
```

## 📊 Monitoring

The web dashboard provides:
- Real-time email processing statistics
- Agent status and health
- Recent activity logs
- Manual control panel
- Spam detection accuracy metrics

## 🛠️ Configuration Options

### Spam Detection Tuning

- `SPAM_CONFIDENCE_THRESHOLD`: Minimum confidence to delete (0.0-1.0)
- `MAX_EMAILS_PER_BATCH`: Batch size for processing
- `EMAIL_CHECK_INTERVAL`: Seconds between checks (when not using IDLE)

### Safety Controls

- `DRY_RUN_MODE`: Preview deletions without executing
- `ENABLE_AUTO_DELETE`: Master switch for deletion
- `MAX_DELETIONS_PER_HOUR`: Rate limit for safety

## 🤝 Contributing

This is a student project for learning purposes. Feel free to:
- Report issues
- Suggest improvements
- Fork and experiment

## 📝 License

MIT License - See LICENSE file for details

## ⚠️ Disclaimer

This software permanently deletes emails. Use at your own risk. Always:
1. Start with `DRY_RUN_MODE=true`
2. Test with a non-critical email account
3. Monitor the system closely
4. Keep backups of important emails

## 🎓 Academic Context

Developed as a 4th-year AI & Data Science engineering project demonstrating:
- Multi-agent systems
- Real-time event processing
- Machine learning integration
- Production software engineering practices

## 📧 Support

For issues or questions, please create an issue in the repository.

---

**Built with ❤️ using Python, AI, and Multi-Agent Systems**
