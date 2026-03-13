import streamlit as st
import requests
import sqlite3
import pandas as pd
import plotly.express as px
import re
from config import DATABASE_NAME

API_URL = "http://127.0.0.1:8000/predict-sentiment"

st.set_page_config(page_title="YouTube Sentiment Dashboard", layout="wide")

st.markdown("""
<style>

/* background */

.stApp {
background: linear-gradient(135deg,#141E30,#243B55);
}

/* title */

.title {
text-align:center;
font-size:42px;
font-weight:bold;
color:white;
margin-bottom:20px;
}

/* metric cards */

.metric-card {
background:#1E222A;
padding:20px;
border-radius:12px;
text-align:center;
box-shadow:0 4px 10px rgba(0,0,0,0.3);
}

/* buttons */

.stButton>button {
background:linear-gradient(90deg,#ff4b2b,#ff416c);
color:white;
border-radius:10px;
height:3em;
font-size:18px;
}

/* dataframe */

div[data-testid="stDataFrame"] {
border-radius:10px;
overflow:hidden;
}

</style>
""", unsafe_allow_html=True)
# --------------------------------
# FUNCTIONS
# --------------------------------

def extract_video_id(url):
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11})"
    match = re.search(regex, url)

    if match:
        return match.group(1)

    return url


def load_data(video_id):

    conn = sqlite3.connect(DATABASE_NAME)

    df = pd.read_sql_query(
        """
        SELECT comment_id, author, comment, likes, sentiment, published_at
        FROM comments
        WHERE video_id = ?
        """,
        conn,
        params=(video_id,)
    )

    conn.close()

    return df


def run_analysis(video_url):

    try:
        response = requests.post(API_URL, json={"VIDEO_ID": video_url})

        if response.status_code == 200:
            return True

    except Exception as e:
        st.error(e)

    return False

def sentiment_metrics(df, title):

    total = len(df)
    positive = (df["sentiment"] == "Positive").sum()
    negative = (df["sentiment"] == "Negative").sum()

    st.subheader(title)

    col1, col2, col3 = st.columns(3)

    col1.metric("💬 Total Comments", total)
    col2.metric("😊 Positive Comments", positive)
    col3.metric("😡 Negative Comments", negative)


def sentiment_chart(df, title):

    sentiment_counts = df["sentiment"].value_counts().reset_index()
    sentiment_counts.columns = ["sentiment", "count"]

    colors = {"Positive": "green", "Negative": "red"}

    fig = px.bar(
        sentiment_counts,
        x="sentiment",
        y="count",
        color="sentiment",
        title=title,
        template="plotly_dark",
        color_discrete_map={
            "Positive": "#00FF9C",
            "Negative": "#FF4B4B"
        }
    )

    fig.update_layout(
        title_x=0.5,
        font=dict(size=16)
    )

    st.plotly_chart(fig, use_container_width=True)


def color_sentiment(val):

    if val == "Positive":
        return "color: green; font-weight: bold"

    if val == "Negative":
        return "color: red; font-weight: bold"

    return ""

def sentiment_timeline(df, title):

    # Convert to datetime
    df["published_at"] = pd.to_datetime(df["published_at"])

    # Extract date
    df["date"] = df["published_at"].dt.date

    # Group by date and sentiment
    timeline = df.groupby(["date", "sentiment"]).size().reset_index(name="count")

    # Create line chart
    fig = px.line(
        timeline,
        x="date",
        y="count",
        color="sentiment",
        markers=True,
        color_discrete_map={
            "Positive": "green",
            "Negative": "red"
        },
        title=title
    )

    st.plotly_chart(fig, use_container_width=True)


# --------------------------------
# INPUT
# --------------------------------

video_url = st.text_input("Enter YouTube Video URL")

analyze = st.button("Analyze / Refresh Comments")

rows = st.slider("Number of comments to display", 100, 2000, 500)

if video_url:

    video_id = extract_video_id(video_url)

    thumbnail = f"https://img.youtube.com/vi/{video_id}/0.jpg"

    st.image(thumbnail, caption="Video Preview", use_container_width=True)

    # Load existing data
    old_df = load_data(video_id)

    if analyze:

        with st.spinner("Checking for new comments..."):

            run_analysis(video_url)

        new_df = load_data(video_id)

        # Identify newly added comments
        if not old_df.empty:

            new_comments = new_df[~new_df["comment_id"].isin(old_df["comment_id"])]

        else:

            new_comments = new_df

        # --------------------------------
        # OLD DATA VISUALIZATION
        # --------------------------------
    

        if not old_df.empty:

            sentiment_metrics(old_df, "📁 Old Comment Statistics")

            sentiment_chart(old_df, "Old Comments Sentiment")
            
            sentiment_timeline(old_df, "Old Comments Sentiment Over Time")

            styled_old = old_df.head(rows).style.applymap(
                color_sentiment,
                subset=["sentiment"]
            )
            csv = old_df.to_csv(index=False).encode("utf-8")

            st.download_button(
            "⬇ Download Old Comments CSV",
            csv,
            "old_comments.csv",
            "text/csv"
            )

            st.dataframe(styled_old)
        # --------------------------------
        # NEW DATA VISUALIZATION
        # --------------------------------

        if not new_comments.empty:

            sentiment_metrics(new_comments, "🆕 New Comment Statistics")

            sentiment_chart(new_comments, "New Comments Sentiment")

            sentiment_timeline(new_comments, "New Comments Sentiment Over Time")

            styled_new = new_comments.head(rows).style.applymap(
                color_sentiment,
                subset=["sentiment"]
            )

            st.dataframe(styled_new)
            # Download button
            csv = new_comments.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇ Download Comments CSV",
                csv,
                "new_comments.csv",
                "text/csv"
            )

        if new_df.empty:

            st.warning("No comments available for this video.")

    # --------------------------------
    # SHOW EXISTING DATA WITHOUT API CALL
    # --------------------------------

    if not old_df.empty:

        st.subheader("📊 Existing Visualization")

        sentiment_chart(old_df, "Stored Sentiment Distribution")

        styled = old_df.head(rows).style.applymap(
            color_sentiment,
            subset=["sentiment"]
        )

        st.dataframe(styled)

    else:

        st.info("No stored comments. Click 'Analyze / Refresh Comments'.")