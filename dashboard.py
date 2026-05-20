"""
Streamlit dashboard for visualizing blockchain portfolio data.
Features: KPIs, pie chart, treemap, asset table, and historical trends.
"""

import logging
import os
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from data_processing import load_latest_portfolio, get_portfolio_summary
import config

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(config.LOG_LEVEL)
handler = logging.FileHandler(config.LOG_FILE)
handler.setFormatter(logging.Formatter(config.LOG_FORMAT))
logger.addHandler(handler)

# Streamlit page configuration
st.set_page_config(
    page_title=config.DASHBOARD_TITLE,
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    [data-testid="stMetricValue"] {
        font-size: 32px;
    }
    [data-testid="stMetricLabel"] {
        font-size: 14px;
    }
</style>
""", unsafe_allow_html=True)


def load_all_portfolio_data():
    """Load all portfolio CSV files for historical analysis."""
    try:
        csv_files = sorted([
            f for f in os.listdir(config.DATA_DIR) 
            if f.startswith('portfolio_') and f.endswith('.csv')
        ])
        
        all_data = []
        for filename in csv_files:
            filepath = os.path.join(config.DATA_DIR, filename)
            df = pd.read_csv(filepath)
            df['file_date'] = filename.replace('portfolio_', '').replace('.csv', '')
            all_data.append(df)
        
        return pd.concat(all_data, ignore_index=True) if all_data else pd.DataFrame()
    except Exception as e:
        logger.error(f"Error loading historical data: {e}")
        return pd.DataFrame()


def render_kpi_section(summary: dict):
    """Render KPI cards."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="💰 Total Portfolio Value",
            value=f"${summary.get('total_value', 0):,.2f}"
        )
    
    with col2:
        st.metric(
            label="📦 Total Assets",
            value=summary.get('total_assets', 0)
        )
    
    with col3:
        st.metric(
            label="🔝 Top Asset",
            value=summary.get('top_asset', 'N/A'),
            delta=f"{summary.get('top_asset_percentage', 0):.1f}% of portfolio"
        )
    
    with col4:
        st.metric(
            label="📊 Average Value/Asset",
            value=f"${summary.get('average_value_per_asset', 0):,.2f}"
        )


def render_pie_chart(df: pd.DataFrame):
    """Render portfolio allocation pie chart."""
    fig = go.Figure(data=[go.Pie(
        labels=df['symbol'],
        values=df['usd_value'],
        hovertemplate='<b>%{label}</b><br>Value: $%{value:,.2f}<br>Percentage: %{percent}<extra></extra>',
    )])
    
    fig.update_layout(
        title="Portfolio Allocation by Asset",
        height=500,
        showlegend=True
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_treemap(df: pd.DataFrame):
    """Render portfolio allocation treemap."""
    fig = px.treemap(
        df,
        labels='symbol',
        values='usd_value',
        color='percentage_of_portfolio',
        color_continuous_scale='RdYlGn',
        hover_data={'symbol': True, 'usd_value': ':.2f', 'percentage_of_portfolio': ':.2f'}
    )
    
    fig.update_layout(
        title="Portfolio Treemap",
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_asset_table(df: pd.DataFrame):
    """Render interactive asset table with sorting and filtering."""
    st.subheader("📋 Asset Details")
    
    # Create columns for filtering
    col1, col2 = st.columns(2)
    
    with col1:
        min_value = st.number_input(
            "Filter by minimum USD value",
            value=0.0,
            step=100.0
        )
    
    with col2:
        symbol_search = st.text_input(
            "Search symbol",
            placeholder="e.g., BTC, ETH"
        ).upper()
    
    # Apply filters
    filtered_df = df.copy()
    
    if min_value > 0:
        filtered_df = filtered_df[filtered_df['usd_value'] >= min_value]
    
    if symbol_search:
        filtered_df = filtered_df[filtered_df['symbol'].str.contains(symbol_search, na=False)]
    
    # Display table
    st.dataframe(
        filtered_df[[
            'rank', 'asset_name', 'symbol', 'balance', 'usd_value', 
            'percentage_of_portfolio'
        ]].rename(columns={
            'rank': 'Rank',
            'asset_name': 'Asset Name',
            'symbol': 'Symbol',
            'balance': 'Balance',
            'usd_value': 'Value (USD)',
            'percentage_of_portfolio': '% of Portfolio'
        }),
        use_container_width=True,
        hide_index=True
    )


def render_historical_chart(historical_df: pd.DataFrame):
    """Render historical portfolio value trend."""
    if historical_df.empty:
        st.info("No historical data available yet. Run daily fetches to see trends.")
        return
    
    # Group by date and sum values
    historical_summary = historical_df.groupby('file_date').agg({
        'usd_value': 'sum'
    }).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=historical_summary['file_date'],
        y=historical_summary['usd_value'],
        mode='lines+markers',
        name='Total Value',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=8)
    ))
    
    fig.update_layout(
        title="Historical Portfolio Value",
        xaxis_title="Date",
        yaxis_title="Total Value (USD)",
        hovermode='x unified',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)


def main():
    """Main dashboard application."""
    st.title(f"🚀 {config.DASHBOARD_TITLE}")
    
    # Sidebar
    st.sidebar.header("Controls")
    
    # Refresh button
    if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()
    
    # Load data
    df = load_latest_portfolio()
    
    if df.empty:
        st.error("No portfolio data found. Please run the data fetcher first.")
        st.info("Run: `python data_fetching.py` and `python data_processing.py` to fetch data.")
        return
    
    # Get summary statistics
    summary = get_portfolio_summary(df)
    
    # Display last updated time
    st.sidebar.info(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Main content
    st.divider()
    
    # KPI section
    st.subheader("Key Performance Indicators")
    render_kpi_section(summary)
    
    st.divider()
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        render_pie_chart(df)
    
    with col2:
        render_treemap(df)
    
    st.divider()
    
    # Asset table
    render_asset_table(df)
    
    st.divider()
    
    # Historical trends
    st.subheader("📈 Historical Trends")
    historical_df = load_all_portfolio_data()
    render_historical_chart(historical_df)
    
    # Footer
    st.divider()
    st.markdown(
        """
        <div style='text-align: center; color: gray; font-size: 12px;'>
        Blockchain Portfolio Tracker | Data from Suivision | Last Updated: 2024
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
