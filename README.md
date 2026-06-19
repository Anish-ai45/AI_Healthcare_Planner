# AI Healthcare Planner

AI-powered healthcare concierge with a FastAPI backend, agent layer, and React dashboard.

## Project structure

- `app/` — FastAPI application and routes
- `agent/` — Healthcare agent, NLP, and LLM integration
- `tools/` — Model loading, schemas, and utilities
- `utils/` — Session storage and shared helpers
- `tests/` — API, agent, and model tests
- `data/` — Healthcare recommendation dataset
- `ai-healthcare-dashboard-connected/` — React + Vite dashboard UI

## Backend setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your API keys and configuration, then start the API:

```bash
uvicorn app.main:app --reload
```

## Frontend setup

```bash
cd ai-healthcare-dashboard-connected
npm install
npm run dev
```

The dashboard connects to the FastAPI `/chat` endpoint. Set `VITE_API_BASE` if the backend runs on a different host or port.

## Tests

```bash
pytest tests/
```
