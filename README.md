# AI Research Assistant

AI Research Assistant is a full-stack research workspace for uploading PDF papers,
building a searchable semantic index, and asking AI-powered questions grounded in
the uploaded documents.

## Features

- PDF upload and text extraction
- Semantic search with FAISS
- Retrieval-augmented AI answers
- Research paper library and metadata
- Paper summaries, comparisons, and evaluations
- React dashboard and responsive interface

## Screenshot

![AI Research Assistant dashboard](screenshots/dashboard.png)

## Tech Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: Python, FastAPI
- Retrieval: FAISS and sentence-transformer embeddings
- AI: Gemini
- Storage: SQLite

## Project Structure

```text
backend/   FastAPI application, PDF processing, database, and RAG services
frontend/  React and Vite user interface
screenshots/
tests/     Project tests
```

## Local Setup

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Add your Gemini API key to `backend/.env`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Configuration

Backend settings are read from `backend/.env`. Start from
`backend/.env.example`; keep API keys and local environment files out of Git.

## Notes

The first backend startup may take longer while the embedding model is downloaded
and loaded. The application uses a local SQLite database and generated indexes
that are not intended to be committed.
