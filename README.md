# Personal AI Voice Assistant

A Dockerized personal AI assistant with FastAPI, PostgreSQL/pgvector, Apache Tika, Gemini text/RAG, Gemini Live voice, and a React dashboard.

## Prerequisites

- Docker Desktop or Docker Engine with Compose
- A Google Gemini API key

## Setup

1. Copy `.env.example` to `.env`.
2. Set `GOOGLE_API_KEY` and, optionally, `SECRET_KEY` and `OWNER_PASSWORD`.
3. Start all services:

```bash
docker compose up -d --build
```

4. Open `http://localhost:3000`.
5. API documentation is at `http://localhost:8000/docs`.

Stop services:

```bash
docker compose down
```

Database data persists in the `postgres_data` named volume.

## Services

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- PostgreSQL: `127.0.0.1:5432`
- Apache Tika: internal Docker service

## Configuration

Text and live voice models are independent:

- `GEMINI_TEXT_MODEL=gemini-2.5-flash`
- `GEMINI_LIVE_MODEL=gemini-live-2.5-flash-native-audio`
- `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`
- `EMBEDDING_DIMENSIONS=3072`

Model availability varies by API account and region. The application reports unavailable Live or text models instead of silently substituting a different model.

## Features

- Profile, knowledge, memories, documents, conversations, settings, and dashboard APIs
- Tika extraction with PyMuPDF, python-docx, openpyxl, python-pptx, and text fallbacks
- Recursive text chunking and pgvector embeddings
- Grounded Gemini chat with retrieved documents and personal facts
- Persistent conversations and messages
- Backend-proxy WebSocket voice using Gemini Live when supported by the configured SDK/model
- React dashboard with text chat and voice controls

## Document Upload

Supported formats: PDF, DOCX, DOC, TXT, Markdown, HTML, CSV, PPTX, XLSX. Upload through the Documents page or:

```bash
curl -F "file=@document.pdf" http://localhost:8000/api/v1/documents/upload
```

## Database and Migrations

The backend creates the pgvector extension and tables at startup. Alembic migrations run before Uvicorn:

```bash
docker compose exec backend alembic upgrade head
```

For an existing database, use the migration only for new schema changes. Do not run `docker compose down -v` unless you intentionally want to delete database data.

## Testing

```bash
cd backend
python -m pytest
cd ../frontend
npm test
npm run build
```

## Security

Set `OWNER_PASSWORD` to require an owner password for REST operations. Set `SECRET_KEY` to a strong random value. Never commit `.env`, API keys, uploaded personal documents, or database dumps. The frontend never receives the Gemini API key.

## Troubleshooting

- Confirm containers are healthy with `docker compose ps`.
- Check backend logs with `docker compose logs -f backend`.
- If an embedding is rejected, confirm `GEMINI_EMBEDDING_MODEL` and `EMBEDDING_DIMENSIONS` match.
- If Live voice is unavailable, verify that the API account supports the configured native-audio model and SDK Live API.
- Tika extraction failures trigger supported local fallback parsers.
