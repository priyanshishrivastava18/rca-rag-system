# RCA RAG System

A root cause analysis system for backend logs using retrieval-augmented generation.

## Features

- Ingest logs from JSON/TXT input
- Normalize and clean log messages
- Build embeddings with `sentence-transformers`
- Store vectors in `chromadb`
- Retrieve similar past incidents
- Generate probable root cause, severity, and fix suggestions using **local Llama models via Ollama**
- Pytest coverage and GitHub Actions CI

## Setup: Install & Run Ollama

1. **Install Ollama** from https://ollama.ai or use Docker:
   ```bash
   docker pull ollama/ollama
   docker run -d -p 11434:11434 --name ollama ollama/ollama
   ```

2. **Pull a Llama model** (inside the container or locally):
   ```bash
   ollama pull llama2
   ```
   Available models: `llama2`, `mistral`, `neural-chat`, `starling-lm`, etc.

3. **Verify Ollama is running**:
   ```bash
   curl http://localhost:11434/api/tags
   ```

## API

- `POST /ingest_logs` - ingest logs via payload or `file_path`
- `POST /analyze` - analyze a new error and produce RCA output
- `GET /similar` - retrieve similar incidents
- `GET /incidents` - list stored logs

## Run locally

1. Install dependencies
   ```bash
   python -m pip install -r requirements.txt
   ```

2. Start Ollama (ensure it's running on `http://localhost:11434`)

3. Start server
   ```bash
   uvicorn app.main:app --reload
   ```

## Configure Ollama URL

Set `OLLAMA_URL` if you want to provide the full Ollama generate endpoint:
```bash
export OLLAMA_URL=http://192.168.1.100:11434/api/generate
uvicorn app.main:app --reload
```

You can also set `OLLAMA_BASE_URL` and the app will call `/api/generate` automatically.

## Example

```bash
curl -X POST http://127.0.0.1:8000/analyze -H 'Content-Type: application/json' -d '{"error_message":"ERROR: Connection timeout in payment service"}'
```

## Testing

```bash
pytest -q
```
