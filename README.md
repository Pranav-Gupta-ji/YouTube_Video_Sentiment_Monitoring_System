# 🎬 YouTube Comment Sentiment Monitoring System

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Machine Learning](https://img.shields.io/badge/ML-Sentiment%20Analysis-orange)
![Database](https://img.shields.io/badge/Database-SQLite-lightgrey)

---

# 🚀 Project Overview

This project is a **YouTube Comment Sentiment Monitoring System** that automatically collects YouTube comments, performs sentiment analysis, and visualizes public opinion trends.

The system is built using:

* **FastAPI** → Backend API service
* **SQLite** → Comment storage
* **Deep Learning** → Sentiment analysis (using Bidirectional GRU)
* **Streamlit** → Visualization dashboard

It is designed to **continuously monitor YouTube comments and analyze sentiment trends over time.**

---

# 🧠 Use Cases

✔ Brand reputation monitoring
✔ Public opinion analysis
✔ Social media sentiment tracking
✔ Audience engagement insights

---

# 🏗 System Architecture

```text
YouTube API
     ↓
FastAPI Backend (main.py)
     ↓
Database Layer (database.py)
     ↓
Sentiment Processing
     ↓
SQLite Database
     ↓
Streamlit Dashboard (streamlit_app.py)
```

---

# 🔄 System Workflow

```text
User / Scheduler
        ↓
FastAPI Endpoint
        ↓
Fetch YouTube Comments
        ↓
Store Comments in Database
        ↓
Run Sentiment Analysis
        ↓
Update Sentiment Column
        ↓
Streamlit Dashboard Displays Results
```

---

# 📂 Project Structure

```
youtube_sentiment_system/

│
├── main.py            # FastAPI backend (API endpoints)
├── streamlit_app.py   # Streamlit dashboard for visualization
├── config.py          # Configuration variables (API keys, settings)
│
└── youtube_comments.db
```

---

# ⚙️ Technologies Used

| Technology       | Purpose                   |
| ---------------- | ------------------------- |
| Python           | Core programming language |
| FastAPI          | Backend API service       |
| Streamlit        | Dashboard visualization   |
| SQLite           | Lightweight database      |
| Pandas           | Data processing           |
| Deep Learning     | Sentiment prediction      |

---

# 📡 API Endpoints

### Check API Status

```
GET /
```

---

### Run Data Collection Pipeline

```
GET /run-pipeline
```

---

### Run Sentiment Analysis

```
GET /run-sentiment
```

---

# 📊 Dashboard

The **Streamlit dashboard** displays:

* Sentiment distribution
* Positive / Negative comment ratio
* Comment trends over time

Run the dashboard:

```bash
streamlit run streamlit_app.py
```

---

# ▶️ Running the Project

### 1️⃣ Install dependencies

```bash
pip install fastapi uvicorn streamlit pandas matplotlib schedule
```

---

### 2️⃣ Start FastAPI Server

```bash
uvicorn main:app --reload
```

API will run at:

```
http://127.0.0.1:8000
```

Swagger documentation:

```
http://127.0.0.1:8000/docs
```

---

### 3️⃣ Start Streamlit Dashboard

```bash
streamlit run streamlit_app.py
```

---

# 🔮 Future Improvements

* Multi-channel YouTube monitoring
* Real-time sentiment alerts
* Transformer-based sentiment models
* Cloud deployment
* Live sentiment dashboard
* Also add cross platform operability such as Instagram post sentiment analysis.

---

# 👨‍💻 Author

Pranav Dinesh Gupta

---

# ⭐ If you found this project useful

Please ⭐ the repository.
