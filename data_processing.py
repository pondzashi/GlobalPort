"""
Data processing module for cleaning and transforming portfolio data.
Uses pandas for data manipulation and CSV export.
"""

import logging
import os
from datetime import datetime
from typing import List, Dict
import pandas as pd
import config

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(config.LOG_LEVEL)
handler = logging.FileHandler(config.LOG_FILE)
handler.setFormatter(logging.Formatter(config.LOG_FORMAT))
logger.addHandler(handler)


def clean_numeric_value(value: str) -> float:
    """
    Clean and convert numeric strings to float.
    Handles various formats: "$1,234.56", "1,234.56", "1234.56", etc.
    
    Args:
        value: String representation of a number
        
    Returns:
        float: Converted numeric value, or 0.0 if conversion fails
    """
    try:
        # Remove common currency symbols and whitespace
        clean_val = value.replace('$', '').replace(',', '').strip()
        return float(clean_val)
    except (ValueError, AttributeError):
        logger.debug(f"Could not convert value '{value}' to float, returning 0.0")
        return 0.0


def clean_percentage(value: str) -> float:
    """
    Clean and convert percentage strings to float.
    
    Args:
        value: String representation of percentage (e.g., "25.5%")
        
    Returns:
        float: Numeric percentage value
    """
    try:
        clean_val = value.replace('%', '').strip()
        return float(clean_val)
    except (ValueError, AttributeError):
        logger.debug(f"Could not convert percentage '{value}', returning 0.0")
        return 0.0


def process_portfolio_data(raw_data: List[Dict]) -> pd.DataFrame:
    """
    Clean, normalize, and transform raw portfolio data into a structured DataFrame.
    
    Args:
        raw_data: List of raw portfolio dictionaries from data_fetching
        
    Returns:
        pd.DataFrame: Cleaned and normalized portfolio data
    """
    if not raw_data:
        logger.warning("No data to process")
        return pd.DataFrame()
    
    logger.info(f"Processing {len(raw_data)} portfolio items")
    
    # Convert to DataFrame
    df = pd.DataFrame(raw_data)
    
    # Clean numeric columns
    df['balance'] = df['balance'].apply(clean_numeric_value)
    df['usd_value'] = df['usd_value'].apply(clean_numeric_value)
    df['percentage_of_portfolio'] = df['percentage_of_portfolio'].apply(clean_percentage)
    
    # Ensure symbol is uppercase
    df['symbol'] = df['symbol'].str.upper()
    
    # Remove duplicates (keep first occurrence)
    df = df.drop_duplicates(subset=['symbol'], keep='first')
    
    # Sort by USD value (highest first)
    df = df.sort_values('usd_value', ascending=False).reset_index(drop=True)
    
    # Add derived fields
    df['rank'] = range(1, len(df) + 1)
    
    # Validate percentages sum to ~100
    total_percentage = df['percentage_of_portfolio'].sum()
    if abs(total_percentage - 100) > 1:
        logger.warning(f"Portfolio percentages sum to {total_percentage}%, expected ~100%")
    
    logger.info(f"Processed data: {len(df)} unique assets")
    logger.info(f"Total portfolio value: ${df['usd_value'].sum():,.2f}")
    
    return df


def save_to_csv(df: pd.DataFrame, output_dir: str = config.DATA_DIR) -> str:
    """
    Save portfolio data to timestamped CSV file.
    
    Args:
        df: DataFrame to save
        output_dir: Directory to save CSV
        
    Returns:
        str: Path to saved CSV file
    """
    if df.empty:
        logger.warning("Cannot save empty DataFrame")
        return ""
    
    # Create timestamp
    timestamp = datetime.now().strftime(config.CSV_TIMESTAMP_FORMAT)
    filename = config.CSV_FILENAME_TEMPLATE.format(timestamp)
    filepath = os.path.join(output_dir, filename)
    
    try:
        df.to_csv(filepath, index=False)
        logger.info(f"Portfolio data saved to {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Error saving CSV: {e}")
        return ""


def load_latest_portfolio(data_dir: str = config.DATA_DIR) -> pd.DataFrame:
    """
    Load the most recent portfolio CSV file.
    
    Args:
        data_dir: Directory containing portfolio CSVs
        
    Returns:
        pd.DataFrame: Latest portfolio data, or empty DataFrame if none found
    """
    try:
        csv_files = [f for f in os.listdir(data_dir) if f.startswith('portfolio_') and f.endswith('.csv')]
        
        if not csv_files:
            logger.warning("No portfolio CSV files found")
            return pd.DataFrame()
        
        # Get most recent file
        latest_file = sorted(csv_files)[-1]
        filepath = os.path.join(data_dir, latest_file)
        
        df = pd.read_csv(filepath)
        logger.info(f"Loaded portfolio data from {latest_file}")
        return df
        
    except Exception as e:
        logger.error(f"Error loading portfolio data: {e}")
        return pd.DataFrame()


def get_portfolio_summary(df: pd.DataFrame) -> Dict:
    """
    Generate summary statistics for the portfolio.
    
    Args:
        df: Portfolio DataFrame
        
    Returns:
        dict: Summary statistics
    """
    if df.empty:
        return {}
    
    return {
        'total_value': df['usd_value'].sum(),
        'total_assets': len(df),
        'top_asset': df.iloc[0]['symbol'] if len(df) > 0 else None,
        'top_asset_value': df.iloc[0]['usd_value'] if len(df) > 0 else 0,
        'top_asset_percentage': df.iloc[0]['percentage_of_portfolio'] if len(df) > 0 else 0,
        'average_value_per_asset': df['usd_value'].mean(),
    }


if __name__ == "__main__":
    # Example: Load and process data
    from data_fetching import fetch_portfolio
    
    raw_data = fetch_portfolio()
    df = process_portfolio_data(raw_data)
    
    if not df.empty:
        filepath = save_to_csv(df)
        summary = get_portfolio_summary(df)
        print(f"Summary: {summary}")
        print(f"\nData saved to: {filepath}")
        print(f"\nFirst 5 assets:\n{df.head()}")
