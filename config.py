"""


Configuration settings for the Blockchain Portfolio Tracker.
"""

import os
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Suivision settings
SUIVISION_URL = "https://suivision.xyz/account/0xeecf66310b9b8fcf3ab62955a9c2849378d297e9e73954ad0760d80cdd985721?tab=Portfolio"
SUIVISION_ROBOTS_TXT = "https://suivision.xyz/robots.txt"

# Web scraping settings
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30  # seconds
RETRY_ATTEMPTS = 3
RETRY_BACKOFF_FACTOR = 2  # exponential backoff multiplier

# Rate limiting
REQUEST_DELAY = 2  # seconds between requests

# CSV settings
CSV_TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"
CSV_FILENAME_TEMPLATE = "portfolio_{}.csv"

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = os.path.join(LOGS_DIR, f"portfolio_tracker_{datetime.now().strftime('%Y%m%d')}.log")

# Dashboard settings
DASHBOARD_PORT = 8501
DASHBOARD_TITLE = "Blockchain Portfolio Tracker"

# Data fields to extract
PORTFOLIO_FIELDS = [
    'asset_name',
    'symbol',
    'balance',
    'usd_value',
    'percentage_of_portfolio',
    'fetched_at'
]

# API Configuration
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY', '')
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Validate API key
if not OPENROUTER_API_KEY:
    import logging
    logger = logging.getLogger(__name__)
    logger.warning("OPENROUTER_API_KEY not found in environment variables")
