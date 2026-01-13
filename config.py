"""
Configuration file for MarketPulse application.
Store your NewsAPI key here or set it as an environment variable.
"""
import os

# NewsAPI Key - Set this as an environment variable or replace with your key
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "a6c3231d8adc44c585982b2db229dac0")

# If you prefer to hardcode (not recommended for production):
# NEWS_API_KEY = "your_newsapi_key_here"
