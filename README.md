# CPT Coding AI Assistant (Local Demo)

A lightweight, end-to-end **agentic AI coding assistant** that takes a clinical encounter from a React frontend, runs tool-using LLM logic against a local CPT/HCPCS CSV lookup, and returns structured coding results.

## What It Does
- Accepts free-text encounter notes from the UI.
- Sends requests to a local FastAPI endpoint.
- Uses an agent workflow to generate CPT/HCPCS codes.
- Looks up code descriptions from `PPRRVU23_JAN.csv`.
- Falls back to web search when local CSV descriptions are missing or unclear.
- Returns both raw model output and parsed multi-code results to the frontend.

## Stack
- Frontend: React + Vite
- Backend: FastAPI
- Data layer: pandas CSV lookup
- LLM orchestration: LangChain + OpenAI

## UI Preview
![CPT Coding AI Assistant UI](assets/ui-preview.png)

## Run Locally
### 0. Configure environment
Create `cpt-coding-ai-assistant-backend/.env` with your own key:
```env
OPENAI_API_KEY=your_openai_api_key
```

### 1. Start backend
```bash
cd "cpt-coding-ai-assistant-backend"
./venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Start frontend
```bash
cd "cpt-coding-ai-assistant-frontend"
npm install
npm run dev
```

### 3. Open app
- `http://localhost:3000`

## API
- `GET /health` -> service health check
- `POST /chat` -> primary coding endpoint
- `POST /codes` -> alias of `/chat`

Request:
```json
{ "text": "Encounter details..." }
```

Response:
```json
{
  "raw": "model output...",
  "codes": [
    { "code": "99214", "desc": "..." },
    { "code": "20610", "desc": "..." }
  ]
}
```

## Why This Project Is Strong
- Clean local architecture: UI -> API -> agent -> data -> UI.
- Production-style boundaries without deployment complexity.
- Supports real-world multi-code encounters, not just single-label outputs.
