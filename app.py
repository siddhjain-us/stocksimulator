"""
MarketPulse - A Multi-Page Stock Market Dashboard
Built with Streamlit, yfinance, and NewsAPI
"""
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from newsapi import NewsApiClient
import pandas as pd
from datetime import datetime, timedelta
from config import NEWS_API_KEY

# Page configuration
st.set_page_config(
    page_title="MarketPulse",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize NewsAPI client
try:
    newsapi = st.secrets["NEWS_API_KEY"]
except Exception as e:
    newsapi = None
    st.warning("NewsAPI not configured. Please set NEWS_API_KEY in config.py or as environment variable.")

# Custom CSS for modern dashboard styling
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .ticker-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        color: white;
        text-align: center;
        margin-bottom: 1rem;
    }
    .ticker-symbol {
        font-size: 1.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .ticker-price {
        font-size: 1.8rem;
        font-weight: bold;
        margin-bottom: 0.3rem;
    }
    .ticker-change {
        font-size: 1rem;
        font-weight: 600;
    }
    .positive {
        color: #00ff88;
    }
    .negative {
        color: #ff4444;
    }
    .news-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
        border-left: 4px solid #1f77b4;
    }
    .news-title {
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .news-source {
        font-size: 0.85rem;
        color: #666;
        margin-bottom: 0.3rem;
    }
    .stock-header {
        font-size: 4rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #666;
        margin-bottom: 0.5rem;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: bold;
        color: #1f77b4;
    }
    </style>
""", unsafe_allow_html=True)


def get_stock_data(ticker_symbol):
    """Fetch stock data using yfinance"""
    try:
        ticker = yf.Ticker(ticker_symbol)
        info = ticker.info
        hist = ticker.history(period="1d", interval="1m")
        
        if hist.empty:
            return None, None
        
        current_price = hist['Close'].iloc[-1]
        previous_close = info.get('previousClose', current_price)
        change = current_price - previous_close
        change_percent = (change / previous_close) * 100 if previous_close else 0
        
        return {
            'ticker': ticker_symbol,
            'current_price': current_price,
            'change': change,
            'change_percent': change_percent,
            'info': info
        }, ticker
    except Exception as e:
        st.error(f"Error fetching data for {ticker_symbol}: {str(e)}")
        return None, None


def get_top_gainers():
    """Fetch top 5 gainers from S&P 500"""
    # Predefined list of popular stocks (S&P 500 subset)
    # tickers = [
    #     'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK.B', 'V', 'JNJ',
    #     'WMT', 'JPM', 'MA', 'PG', 'UNH', 'HD', 'DIS', 'BAC', 'ADBE', 'NFLX',
    #     'PYPL', 'CMCSA', 'XOM', 'VZ', 'CSCO', 'NKE', 'MRK', 'PFE', 'T', 'INTC',
    #     'ABT', 'COST', 'CVX', 'AVGO', 'PEP', 'TMO', 'ACN', 'WFC', 'MCD', 'ABBV',
    #     'CRM', 'MDT', 'NEE', 'LIN', 'BMY', 'AMGN', 'PM', 'TXN', 'RTX', 'HON'
    # ]
    
    # gainers = []
    
    # for ticker_symbol in tickers:
    #     try:
    #         ticker = yf.Ticker(ticker_symbol)
    #         hist = ticker.history(period="2d")
            
    #         if len(hist) >= 2:
    #             current_price = hist['Close'].iloc[-1]
    #             previous_price = hist['Close'].iloc[-2]
    #             change_percent = ((current_price - previous_price) / previous_price) * 100
                
    #             gainers.append({
    #                 'ticker': ticker_symbol,
    #                 'price': current_price,
    #                 'change_percent': change_percent
    #             })
    #     except Exception:
    #         continue
    
    # # Sort by change_percent descending and return top 5
    # gainers.sort(key=lambda x: x['change_percent'], reverse=True)
    # return gainers[:5]
    all_tickers = get_sp500_tickers()
    # To keep it fast for the landing page, we'll check the top 50 by default
    sample_tickers = all_tickers[:50] 
    
    gainers = []
    # yfinance.download is much faster for multiple tickers at once
    data = yf.download(sample_tickers, period="2d", group_by='ticker', silent=True)
    
    for ticker_symbol in sample_tickers:
        try:
            ticker_data = data[ticker_symbol]
            if len(ticker_data) >= 2:
                current = ticker_data['Close'].iloc[-1]
                prev = ticker_data['Close'].iloc[-2]
                change = ((current - prev) / prev) * 100
                gainers.append({'ticker': ticker_symbol, 'price': current, 'change_percent': change})
        except:
            continue
            
    gainers.sort(key=lambda x: x['change_percent'], reverse=True)
    return gainers[:5]


def get_market_news():
    """Fetch latest market news from NewsAPI"""
    if not newsapi:
        return []
    
    try:
        top_headlines = newsapi.get_top_headlines(
            category='business',
            q='stocks',
            language='en',
            page_size=8
        )
        return top_headlines.get('articles', [])
    except Exception as e:
        st.warning(f"Could not fetch news: {str(e)}")
        return []

@st.cache_data(ttl=86400) # Cache for 24 hours
def get_sp500_tickers():
    """Dynamically scrape S&P 500 tickers from Wikipedia"""
    try:
        table = pd.read_html('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')
        df = table[0]
        # yfinance uses '-' instead of '.' for stock classes
        tickers = df['Symbol'].str.replace('.', '-', regex=False).tolist()
        return tickers
    except Exception as e:
        st.error(f"Error scraping S&P 500: {e}")
        return ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA'] # Fallback

def get_stock_news(ticker_symbol):
    """Fetch news specific to a ticker"""
    if not newsapi:
        return []
    
    try:
        articles = newsapi.get_everything(
            q=ticker_symbol,
            language='en',
            sort_by='relevancy',
            page_size=5
        )
        return articles.get('articles', [])
    except Exception as e:
        st.warning(f"Could not fetch news for {ticker_symbol}: {str(e)}")
        return []


def render_ticker_card(ticker_symbol, price, change_percent):
    """Render a styled ticker card"""
    color_class = "positive" if change_percent >= 0 else "negative"
    sign = "+" if change_percent >= 0 else ""
    
    return f"""
    <div class="ticker-card">
        <div class="ticker-symbol">{ticker_symbol}</div>
        <div class="ticker-price">${price:.2f}</div>
        <div class="ticker-change {color_class}">{sign}{change_percent:.2f}%</div>
    </div>
    """


def render_news_card(article):
    """Render a styled news card"""
    title = article.get('title', 'No title')
    source = article.get('source', {}).get('name', 'Unknown source')
    url = article.get('url', '#')
    
    return f"""
    <div class="news-card">
        <div class="news-title"><a href="{url}" target="_blank">{title}</a></div>
        <div class="news-source">{source}</div>
    </div>
    """


def landing_page():
    """Main landing page"""
    st.markdown('<div class="main-header">📈 MarketPulse</div>', unsafe_allow_html=True)
    
    # Search bar
    col_search = st.columns([3, 1])
    with col_search[0]:
        search_ticker = st.text_input(
            "🔍 Search for a stock ticker (e.g., AAPL, MSFT, TSLA)",
            placeholder="Enter ticker symbol...",
            key="search_input"
        )
    
    with col_search[1]:
        st.write("")  # Spacing
        st.write("")  # Spacing
        if st.button("Search", type="primary"):
            if search_ticker:
                st.query_params.update({"ticker": search_ticker.upper()})
                st.rerun()
    
    # Check if ticker is in query params
    if "ticker" in st.query_params:
        ticker = st.query_params["ticker"]
        st.query_params.clear()
        st.session_state.selected_ticker = ticker
        st.rerun()
    
    # Main layout: 70/30 split
    col_main, col_sidebar = st.columns([7, 3])
    
    with col_main:
        # Section 1: Today's Top 5 Picks
        st.markdown("### 🎯 Today's Top 5 Picks")
        top_picks = ['AAPL', 'MSFT', 'TSLA', 'NVDA', 'GOOGL']
        cols = st.columns(5)
        
        for idx, ticker_symbol in enumerate(top_picks):
            with cols[idx]:
                data, _ = get_stock_data(ticker_symbol)
                if data:
                    st.markdown(
                        render_ticker_card(
                            ticker_symbol,
                            data['current_price'],
                            data['change_percent']
                        ),
                        unsafe_allow_html=True
                    )
                    # Make card clickable
                    if st.button(f"View {ticker_symbol}", key=f"pick_{ticker_symbol}"):
                        st.session_state.selected_ticker = ticker_symbol
                        st.rerun()
        
        st.markdown("---")
        
        # Section 2: Today's Top 5 Gainers
        st.markdown("### 📊 Today's Top 5 Gainers")
        with st.spinner("Fetching top gainers..."):
            gainers = get_top_gainers()
        
        if gainers:
            cols = st.columns(5)
            for idx, gainer in enumerate(gainers):
                with cols[idx]:
                    st.markdown(
                        render_ticker_card(
                            gainer['ticker'],
                            gainer['price'],
                            gainer['change_percent']
                        ),
                        unsafe_allow_html=True
                    )
                    if st.button(f"View {gainer['ticker']}", key=f"gainer_{gainer['ticker']}"):
                        st.session_state.selected_ticker = gainer['ticker']
                        st.rerun()
        else:
            st.info("Unable to fetch gainers data at this time.")
    
    with col_sidebar:
        # Section 3: Latest Market News
        st.markdown("### 📰 Latest Market News")
        with st.spinner("Fetching news..."):
            news_articles = get_market_news()
        
        if news_articles:
            for article in news_articles:
                st.markdown(render_news_card(article), unsafe_allow_html=True)
        else:
            st.info("News unavailable. Please configure NewsAPI key in config.py")


def stock_detail_page(ticker_symbol):
    """Stock detail page with chart, metrics, and news"""
    data, ticker = get_stock_data(ticker_symbol)
    
    if not data:
        st.error(f"❌ Ticker '{ticker_symbol}' not found or data unavailable.")
        if st.button("← Back to Home"):
            if 'selected_ticker' in st.session_state:
                del st.session_state.selected_ticker
            st.rerun()
        return
    
    # Header
    change_color = "positive" if data['change'] >= 0 else "negative"
    sign = "+" if data['change'] >= 0 else ""
    
    st.markdown(f'<div class="stock-header">{ticker_symbol}</div>', unsafe_allow_html=True)
    
    col_price = st.columns([2, 1, 1])
    with col_price[0]:
        st.markdown(f"### ${data['current_price']:.2f}")
    with col_price[1]:
        st.markdown(f"### <span class='{change_color}'>{sign}${data['change']:.2f}</span>", unsafe_allow_html=True)
    with col_price[2]:
        st.markdown(f"### <span class='{change_color}'>{sign}{data['change_percent']:.2f}%</span>", unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Timeframe selector
    timeframe = st.radio(
        "Select Timeframe:",
        ["1D", "5D", "1M", "6M", "1Y", "5Y", "Max"],
        horizontal=True,
        key="timeframe"
    )
    
    # Map timeframe to yfinance period
    period_map = {
        "1D": ("1d", "5m"),
        "5D": ("5d", "1h"),
        "1M": ("1mo", "1d"),
        "6M": ("6mo", "1d"),
        "1Y": ("1y", "1d"),
        "5Y": ("5y", "1wk"),
        "Max": ("max", "1mo")
    }
    
    period, interval = period_map[timeframe]
    
    # Fetch historical data
    with st.spinner(f"Loading {timeframe} data..."):
        try:
            hist = ticker.history(period=period, interval=interval)
            
            if hist.empty:
                st.error("No historical data available for this timeframe.")
            else:
                # Create interactive chart
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=hist.index,
                    y=hist['Close'],
                    mode='lines',
                    name='Close Price',
                    line=dict(color='#1f77b4', width=2)
                ))
                
                fig.update_layout(
                    title=f"{ticker_symbol} Stock Price - {timeframe}",
                    xaxis_title="Date",
                    yaxis_title="Price ($)",
                    hovermode='x unified',
                    template='plotly_white',
                    height=500
                )
                
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading chart data: {str(e)}")
    
    st.markdown("---")
    
    # Key Metrics Table
    st.markdown("### 📊 Key Metrics")
    info = data['info']
    
    metrics = [
        ("P/E Ratio", info.get('trailingPE', 'N/A')),
        ("Market Cap", format_market_cap(info.get('marketCap', 0))),
        ("52-Week High", f"${info.get('fiftyTwoWeekHigh', 'N/A')}"),
        ("52-Week Low", f"${info.get('fiftyTwoWeekLow', 'N/A')}"),
        ("Dividend Yield", f"{info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0:.2f}%"),
        ("Volume", format_volume(info.get('volume', 0)))
    ]
    
    cols = st.columns(3)
    for idx, (label, value) in enumerate(metrics):
        with cols[idx % 3]:
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Stock-Specific News
    st.markdown("### 📰 News About " + ticker_symbol)
    with st.spinner("Fetching news..."):
        stock_news = get_stock_news(ticker_symbol)
    
    if stock_news:
        for article in stock_news:
            st.markdown(render_news_card(article), unsafe_allow_html=True)
    else:
        st.info(f"No recent news found for {ticker_symbol}")
    
    # Back button
    st.markdown("---")
    if st.button("← Back to Home"):
        if 'selected_ticker' in st.session_state:
            del st.session_state.selected_ticker
        st.rerun()


def format_market_cap(value):
    """Format market cap in billions or millions"""
    if value == 'N/A' or value == 0:
        return 'N/A'
    if value >= 1e12:
        return f"${value/1e12:.2f}T"
    elif value >= 1e9:
        return f"${value/1e9:.2f}B"
    elif value >= 1e6:
        return f"${value/1e6:.2f}M"
    else:
        return f"${value:,.0f}"


def format_volume(value):
    """Format volume in millions or thousands"""
    if value == 0:
        return 'N/A'
    if value >= 1e6:
        return f"{value/1e6:.2f}M"
    elif value >= 1e3:
        return f"{value/1e3:.2f}K"
    else:
        return f"{value:,.0f}"


# Main app logic
def main():
    # Check if a ticker is selected
    if 'selected_ticker' in st.session_state:
        stock_detail_page(st.session_state.selected_ticker)
    else:
        landing_page()


if __name__ == "__main__":
    main()
