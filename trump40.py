import streamlit as st
import requests
import pandas as pd
import feedparser
from datetime import datetime
import sqlite3

# -------------------------------
# PAGE CONFIG
# -------------------------------
st.set_page_config(page_title="Economic Dashboard", layout="wide")
st.title("🌍 Economic Intelligence Dashboard")

# -------------------------------
# DATABASE SETUP
# -------------------------------
conn = sqlite3.connect("news.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS news (
    title TEXT,
    date TEXT,
    link TEXT,
    sentiment TEXT
)
""")
conn.commit()

# -------------------------------
# SIDEBAR FILTERS
# -------------------------------
st.sidebar.header("Filters")

country_codes = {
    "India": "IN",
    "United States": "US",
    "China": "CN",
    "Germany": "DE"
}

indicator_codes = {
    "Inflation (CPI)": "PCPI_IX",
    "GDP Growth": "NGDP_RPCH",
    "Unemployment Rate": "LUR"
}

selected_country = st.sidebar.selectbox("Select Country", list(country_codes.keys()))
selected_indicator = st.sidebar.selectbox("Select Indicator", list(indicator_codes.keys()))

start_date = st.sidebar.date_input("Start Date", datetime(2025, 4, 1))
end_date = st.sidebar.date_input("End Date", datetime(2026, 2, 28))

# -------------------------------
# SIMPLE SENTIMENT (NO TEXTBLOB)
# -------------------------------
def simple_sentiment(text):
    positive_words = ["growth", "rise", "positive", "improve", "gain"]
    negative_words = ["fall", "drop", "crisis", "decline", "loss"]

    text = text.lower()

    for word in positive_words:
        if word in text:
            return "Positive"

    for word in negative_words:
        if word in text:
            return "Negative"

    return "Neutral"

# -------------------------------
# IMF DATA
# -------------------------------
st.header("📊 IMF Data")

def fetch_imf():
    try:
        country = country_codes[selected_country]
        indicator = indicator_codes[selected_indicator]

        url = f"https://dataservices.imf.org/REST/SDMX_JSON.svc/CompactData/WEO/A.{country}.{indicator}"

        response = requests.get(url, timeout=10)
        data = response.json()

        records = data['CompactData']['DataSet']['Series']['Obs']

        rows = []
        for r in records:
            year = int(r['@TIME_PERIOD'])
            value = float(r['@OBS_VALUE'])

            if start_date.year <= year <= end_date.year:
                rows.append({"Year": year, "Value": value})

        return pd.DataFrame(rows)

    except:
        return pd.DataFrame()

imf_df = fetch_imf()

if not imf_df.empty:
    st.line_chart(imf_df.set_index("Year"))
    st.dataframe(imf_df)
else:
    st.warning("IMF data not available.")

# -------------------------------
# TIMES OF INDIA NEWS
# -------------------------------
st.header("📰 Times of India News")

def fetch_news():
    try:
        feed_url = "https://timesofindia.indiatimes.com/rssfeedstopstories.cms"
        feed = feedparser.parse(feed_url)

        news_data = []

        for entry in feed.entries:
            if hasattr(entry, "published_parsed"):
                published = datetime(*entry.published_parsed[:6])

                if start_date <= published <= end_date:
                    sentiment = simple_sentiment(entry.title)

                    news_data.append({
                        "Title": entry.title,
                        "Date": published,
                        "Sentiment": sentiment
                    })

                    cursor.execute(
                        "INSERT INTO news VALUES (?,?,?,?)",
                        (entry.title, str(published), entry.link, sentiment)
                    )
                    conn.commit()

        return pd.DataFrame(news_data)

    except:
        return pd.DataFrame()

news_df = fetch_news()

if not news_df.empty:
    st.dataframe(news_df)

    sentiment_count = news_df["Sentiment"].value_counts()
    st.bar_chart(sentiment_count)
else:
    st.info("No news found in selected date range.")

# -------------------------------
# STORED DATABASE NEWS
# -------------------------------
st.header("📂 Stored News")
stored_df = pd.read_sql("SELECT * FROM news", conn)
st.dataframe(stored_df)

st.success("App Loaded Successfully 🚀")
