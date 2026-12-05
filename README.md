# KIT AI Voice Assistant 🎓

AI-powered college voice assistant for KIT students and teachers.

**Live App:** https://kit-ai-voice-assistant.streamlit.app

## Features
- Voice + text queries (Groq Whisper speech-to-text)
- AI answers using Groq LLM with RAG over college documents
- Student/Teacher login via College REST API
- Attendance, timetable, academics, leave requests, placements, calendar
- Voice responses using gTTS

## Architecture
| File | Purpose |
|------|---------|
| app.py | Streamlit UI |
| ai_agent.py | LLM agent and tool routing |
| college_api.py | College REST API client |
| rag.py | Document retrieval (PyMuPDF + TF-IDF) |
| voice.py | Speech-to-text and text-to-speech |
| history.py | Conversation history |

## Setup
pip install -r requirements.txt

Create `.env`:
GROQ_API_KEY=your_key
COLLEGE_API_URL=https://ht.knowvally.com
COLLEGE_API_KEY=your_key

streamlit run app.py

## Security
API keys are stored in `.env` / Streamlit Secrets and are never committed.
