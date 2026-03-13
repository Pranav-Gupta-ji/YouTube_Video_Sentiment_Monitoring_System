from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv("YOUTUBE_API_KEY")

DATABASE_NAME = os.getenv("DATABASE_NAME")
