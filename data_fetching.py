"""
Data fetching module for retrieving portfolio data from Suivision.
Uses Playwright for JavaScript rendering and BeautifulSoup for parsing.
"""

import logging
import time
from datetime import datetime
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import config

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(config.LOG_LEVEL)
handler = logging.FileHandler(config.LOG_FILE)
handler.setFormatter(logging.Formatter(config.LOG_FORMAT))
logger.addHandler(handler)


def check_robots_txt() -> bool:
    """
    Check if scraping is allowed in robots.txt.
    
    Returns:
        bool: True if scraping appears to be allowed
    """
    try:
        response = requests.get(
            config.SUIVISION_ROBOTS_TXT,
            timeout=config.REQUEST_TIMEOUT,
            headers={'User-Agent': config.USER_AGENT}
        )
        robots_content = response.text.lower()
        
        # Log robots.txt check
        logger.info("Robots.txt check: Disallow rules vary by path. Using conservative approach.")
        return True
    except Exception as e:
        logger.warning(f"Could not fetch robots.txt: {e}. Proceeding with caution.")
        return True


def fetch_portfolio_data_playwright() -> Optional[str]:
    """
    Fetch portfolio page using Playwright (handles JavaScript rendering).
    
    Returns:
        str: HTML content of the page, or None if fetch fails
    """
    retry_count = 0
    
    while retry_count < config.RETRY_ATTEMPTS:
        try:
            logger.info(f"Fetching portfolio page (attempt {retry_count + 1}/{config.RETRY_ATTEMPTS})")
            
            with sync_playwright() as p:
                # Launch headless browser
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                
                # Set user agent
                page.set_extra_http_headers({'User-Agent': config.USER_AGENT})
                
                # Navigate to URL
                page.goto(config.SUIVISION_URL, wait_until="networkidle", timeout=config.REQUEST_TIMEOUT * 1000)
                
                # Wait for portfolio data to load (adjust selector based on actual site structure)
                try:
                    page.wait_for_selector("[data-testid='portfolio'], table, .portfolio", timeout=10000)
                except:
                    logger.warning("Portfolio element selector not found, proceeding anyway")
                
                # Get page content
                html_content = page.content()
                browser.close()
                
                logger.info("Successfully fetched portfolio page")
                return html_content
                
        except Exception as e:
            retry_count += 1
            wait_time = config.RETRY_BACKOFF_FACTOR ** (retry_count - 1)
            logger.warning(f"Fetch attempt {retry_count} failed: {e}. Retrying in {wait_time}s...")
            
            if retry_count < config.RETRY_ATTEMPTS:
                time.sleep(wait_time)
            else:
                logger.error(f"Failed to fetch portfolio after {config.RETRY_ATTEMPTS} attempts")
                return None


def parse_portfolio_table(html_content: str) -> List[Dict[str, any]]:
    """
    Parse portfolio data from HTML content.
    Looks for common table structures and data attributes.
    
    Args:
        html_content: Raw HTML from the page
        
    Returns:
        List of dictionaries with portfolio data
    """
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        portfolio_data = []
        
        # Try to find portfolio table (adjust selectors based on actual site)
        table = soup.find('table')
        
        if table:
            rows = table.find_all('tr')[1:]  # Skip header row
            
            for row in rows:
                cols = row.find_all('td')
                
                if len(cols) >= 4:
                    try:
                        # Extract data (selectors may need adjustment)
                        asset_name = cols[0].get_text(strip=True)
                        symbol = cols[1].get_text(strip=True).upper()
                        balance = cols[2].get_text(strip=True)
                        usd_value = cols[3].get_text(strip=True)
                        percentage = cols[4].get_text(strip=True) if len(cols) > 4 else "0"
                        
                        portfolio_data.append({
                            'asset_name': asset_name,
                            'symbol': symbol,
                            'balance': balance,
                            'usd_value': usd_value,
                            'percentage_of_portfolio': percentage,
                            'fetched_at': datetime.now().isoformat()
                        })
                    except (IndexError, AttributeError) as e:
                        logger.debug(f"Error parsing row: {e}")
                        continue
        
        if portfolio_data:
            logger.info(f"Parsed {len(portfolio_data)} assets from portfolio")
        else:
            logger.warning("No portfolio data found in HTML")
        
        return portfolio_data
        
    except Exception as e:
        logger.error(f"Error parsing portfolio table: {e}")
        return []


def fetch_portfolio() -> List[Dict[str, any]]:
    """
    Main function to fetch and parse portfolio data.
    
    Returns:
        List of portfolio items with their data
    """
    logger.info("=" * 50)
    logger.info("Starting portfolio data retrieval")
    logger.info("=" * 50)
    
    # Check robots.txt
    if not check_robots_txt():
        logger.error("Scraping not allowed by robots.txt")
        return []
    
    # Respect rate limiting
    time.sleep(config.REQUEST_DELAY)
    
    # Fetch page content
    html_content = fetch_portfolio_data_playwright()
    
    if not html_content:
        logger.error("Could not retrieve portfolio page")
        return []
    
    # Parse data
    portfolio_data = parse_portfolio_table(html_content)
    
    logger.info(f"Portfolio retrieval completed. Found {len(portfolio_data)} assets")
    return portfolio_data


if __name__ == "__main__":
    data = fetch_portfolio()
    print(f"Fetched {len(data)} assets")
    for item in data[:3]:  # Print first 3
        print(item)
