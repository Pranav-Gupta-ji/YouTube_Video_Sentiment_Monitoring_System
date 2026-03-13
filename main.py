import os
import re
import logging
import sqlite3
import joblib
import pandas as pd
import tensorflow as tf

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from googleapiclient.discovery import build
from keras.preprocessing.sequence import pad_sequences
from config import DATABASE_NAME, API_KEY
from huggingface_hub import hf_hub_download
# ----------------------------------------
# LOGGING SETUP
# ----------------------------------------

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/app.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

logger.info("Application starting...")


# ----------------------------------------
# LOAD MODEL AND TOKENIZER
# ----------------------------------------
model_path = hf_hub_download(
    repo_id="Pranav-Guptaji/Sentiment_Analysis_model",
    filename="best_model.keras"
)

tokenizer_path = hf_hub_download(
    repo_id="Pranav-Guptaji/Sentiment_Analysis_model",
    filename="tokenizer.joblib"
)
try:

    model = tf.keras.models.load_model(model_path, compile=False)
    tokenizer = joblib.load(tokenizer_path)
    max_len = 153
    logger.info("Model and tokenizer loaded successfully")

except Exception as e:
    logger.error(f"Model loading failed: {e}")
    raise


# ----------------------------------------
# FASTAPI APP
# ----------------------------------------

app = FastAPI(title="YouTube Video Sentiment Analysis API")


# ----------------------------------------
# REQUEST MODEL
# ----------------------------------------

class SentimentRequest(BaseModel):

    VIDEO_ID: str = Field(..., description="YouTube Video ID or URL")

    @field_validator('VIDEO_ID')
    @classmethod
    def extract_video_id(cls, v):

        regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
        match = re.search(regex, v)

        if match:
            return match.group(1)

        if len(v) == 11:
            return v

        raise ValueError("Invalid YouTube URL or Video ID")


# ----------------------------------------
# YOUTUBE API
# ----------------------------------------

youtube = build("youtube", "v3", developerKey=API_KEY)


# ----------------------------------------
# TEXT CLEANING
# ----------------------------------------

def basic_clean(text):

    if not text:
        return ""

    text = text.strip()
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"<.?>", "", text)
    text = re.sub(r"\s+", " ", text)

    return text


# ----------------------------------------
# FETCH YOUTUBE COMMENTS
# ----------------------------------------

def fetch_youtube_comments(video_id):

    try:

        logger.info(f"Fetching comments for video {video_id}")

        comments = []
        next_page_token = None

        while True:

            request = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                order="time",
                pageToken=next_page_token
            )

            response = request.execute()

            for item in response["items"]:

                snippet = item["snippet"]["topLevelComment"]["snippet"]

                comments.append([
                    item["id"],
                    video_id,
                    snippet["authorDisplayName"],
                    snippet["textDisplay"],
                    snippet["likeCount"],
                    snippet["publishedAt"]
                ])

            next_page_token = response.get("nextPageToken")

            if not next_page_token:
                break

        df = pd.DataFrame(
            comments,
            columns=[
                "comment_id",
                "video_id",
                "author",
                "comment",
                "likes",
                "published_at"
            ]
        )

        df["clean_comment"] = df["comment"].apply(basic_clean)

        logger.info(f"{len(df)} comments fetched")

        return df

    except Exception as e:
        logger.error(f"YouTube API error: {e}")
        raise


# ----------------------------------------
# DATABASE FUNCTIONS
# ----------------------------------------

def create_connection():
    return sqlite3.connect(DATABASE_NAME)


def store_comments(df):

    try:

        conn = create_connection()
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            comment_id TEXT PRIMARY KEY,
            video_id TEXT,
            author TEXT,
            comment TEXT,
            clean_comment TEXT,
            likes INTEGER,
            published_at TEXT,
            sentiment TEXT
        )
        """)

        for _, row in df.iterrows():

            cursor.execute("""
            INSERT OR IGNORE INTO comments
            (comment_id, video_id, author, comment, clean_comment, likes, published_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                row["comment_id"],
                row["video_id"],
                row["author"],
                row["comment"],
                row["clean_comment"],
                row["likes"],
                row["published_at"]
            ))

        conn.commit()
        conn.close()

        logger.info(f"{len(df)} comments stored in database")

    except Exception as e:
        logger.error(f"Database insert error: {e}")
        raise


# ----------------------------------------
# LOAD COMMENTS WITHOUT SENTIMENT
# ----------------------------------------

def load_unpredicted_comments():

    try:

        conn = create_connection()

        df = pd.read_sql_query(
            "SELECT comment_id, clean_comment FROM comments WHERE sentiment IS NULL",
            conn
        )

        conn.close()

        logger.info(f"{len(df)} comments loaded for prediction")

        return df

    except Exception as e:

        logger.error(f"Database read error: {e}")
        raise


# ----------------------------------------
# MODEL INPUT PREPARATION
# ----------------------------------------

def prepare_model_input(texts):

    sequences = tokenizer.texts_to_sequences(texts)

    padded = pad_sequences(
        sequences,
        maxlen=max_len,
        padding="post",
        truncating="post"
    )

    return padded


# ----------------------------------------
# SENTIMENT PREDICTION
# ----------------------------------------

def predict_sentiments(df):

    try:

        logger.info("Preparing model input")

        X = prepare_model_input(df["clean_comment"].tolist())

        logger.info("Running sentiment model")

        predictions = model.predict(X)

        sentiments = []

        for p in predictions:

            if p > 0.5:
                sentiments.append("Negative")
            else:
                sentiments.append("Positive")

        df["sentiment"] = sentiments

        logger.info("Prediction completed")

        return df

    except Exception as e:

        logger.error(f"Model prediction error: {e}")
        raise


# ----------------------------------------
# UPDATE SENTIMENT IN DATABASE
# ----------------------------------------

def update_sentiments(df):

    try:

        conn = create_connection()
        cursor = conn.cursor()

        for _, row in df.iterrows():

            cursor.execute(
                """
                UPDATE comments
                SET sentiment = ?
                WHERE comment_id = ?
                """,
                (row["sentiment"], row["comment_id"])
            )

        conn.commit()
        conn.close()

        logger.info("Database sentiment updated")

    except Exception as e:

        logger.error(f"Database update error: {e}")
        raise


# ----------------------------------------
# SENTIMENT PIPELINE
# ----------------------------------------

def run_sentiment_pipeline():

    logger.info("Starting sentiment pipeline")

    df = load_unpredicted_comments()

    if df.empty:
        logger.info("No new comments to analyze")
        return

    df = predict_sentiments(df)

    update_sentiments(df)

    logger.info("Sentiment pipeline completed")


# ----------------------------------------
# API ENDPOINT
# ----------------------------------------
@app.get("/")
def home():
    return {"message": "YouTube Comment Sentiment Analysis API is running"}

@app.post("/predict-sentiment")

def predict_sentiment(request: SentimentRequest):

    try:

        video_id = request.VIDEO_ID

        logger.info(f"API request received for video {video_id}")

        df = fetch_youtube_comments(video_id)

        store_comments(df)

        run_sentiment_pipeline()

        return {"message": "Sentiment analysis completed"}

    except Exception as e:

        logger.error(f"API error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )