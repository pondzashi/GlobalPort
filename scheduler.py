"""
Scheduler module for automating daily portfolio data retrieval.
Can be run standalone or integrated with Windows Task Scheduler.
"""

import logging
import schedule
import time
from datetime import datetime
from data_fetching import fetch_portfolio
from data_processing import process_portfolio_data, save_to_csv
import config

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(config.LOG_LEVEL)
handler = logging.FileHandler(config.LOG_FILE)
handler.setFormatter(logging.Formatter(config.LOG_FORMAT))
logger.addHandler(handler)


def fetch_and_save_portfolio():
    """
    Execute portfolio fetch and save workflow.
    This is the main task that runs on schedule.
    """
    logger.info("=" * 60)
    logger.info("SCHEDULED TASK: Portfolio Data Retrieval Started")
    logger.info(f"Time: {datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    try:
        # Fetch raw data
        raw_data = fetch_portfolio()
        
        if not raw_data:
            logger.error("No data retrieved from Suivision")
            return False
        
        # Process data
        df = process_portfolio_data(raw_data)
        
        if df.empty:
            logger.error("No data after processing")
            return False
        
        # Save to CSV
        filepath = save_to_csv(df)
        
        if not filepath:
            logger.error("Failed to save CSV")
            return False
        
        logger.info(f"Task completed successfully. Data saved to {filepath}")
        return True
        
    except Exception as e:
        logger.error(f"Task failed with error: {e}", exc_info=True)
        return False
    finally:
        logger.info("=" * 60)


def schedule_daily_fetch(hour: int = 10, minute: int = 0):
    """
    Schedule daily portfolio fetch at specified time.
    
    Args:
        hour: Hour in 24-hour format (0-23)
        minute: Minute (0-59)
    """
    time_str = f"{hour:02d}:{minute:02d}"
    schedule.every().day.at(time_str).do(fetch_and_save_portfolio)
    logger.info(f"Scheduled daily fetch at {time_str}")


def run_scheduler():
    """
    Run the scheduler in continuous mode.
    This should be run as a background service or batch job.
    """
    logger.info("Starting scheduler...")
    
    # Schedule daily fetch at 10:00 AM (can be customized)
    schedule_daily_fetch(hour=10, minute=0)
    
    # Keep scheduler running
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            break
        except Exception as e:
            logger.error(f"Scheduler error: {e}", exc_info=True)
            time.sleep(60)


def run_once():
    """
    Run portfolio fetch once and exit.
    Useful for testing or one-off execution via Task Scheduler.
    """
    logger.info("Running one-time portfolio fetch")
    success = fetch_and_save_portfolio()
    return 0 if success else 1


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        # Run once mode: python scheduler.py once
        exit_code = run_once()
        sys.exit(exit_code)
    else:
        # Continuous scheduler mode: python scheduler.py
        run_scheduler()
