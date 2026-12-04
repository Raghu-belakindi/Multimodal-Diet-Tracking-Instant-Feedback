# 🥗 Multimodal Diet Tracking & Instant Feedback

An AI-powered diet tracking web application built with **Streamlit** and **Google Gemini AI**.

## ✨ Features

| Feature | Description |
|---|---|
| 📸 **Image Analysis** | Upload a food photo — Gemini identifies items & estimates full nutrition |
| ✍️ **Text Log** | Describe your meal in natural language for instant nutrition breakdown |
| 📋 **Meal History** | View all logged meals with charts and CSV export |
| 🤖 **AI Diet Coach** | Get personalised dietary advice based on your meal log |
| 🍳 **Recipe Ideas** | Generate healthy recipes from your available ingredients |
| 💧 **Water Tracker** | Track daily water intake against your goal |

## 🚀 Quick Start

```bash
# Install dependencies
pip install streamlit google-genai Pillow

# Run the app
streamlit run app.py
```

Open your browser at **http://localhost:8501**

## 🛠️ Tech Stack

- **Frontend / Server:** Streamlit
- **AI Model:** Google Gemini 2.0 Flash Lite (via `google-genai` REST SDK)
- **Image Processing:** Pillow
- **Charts:** Streamlit native charts
- **Export:** Python stdlib `csv`

## 📦 Dependencies

```
streamlit
google-genai
Pillow
```

> No native compiled DLLs required — runs even in restricted environments.

## 📁 Project Structure

```
app.py            ← Main Streamlit application
requirements.txt  ← Python dependencies
README.md         ← This file
```

## 🔑 API Key

The app uses Google Gemini API. Update `GEMINI_API_KEY` in `app.py` with your own key.

---
Built with ❤️ using Streamlit & Google Gemini AI
