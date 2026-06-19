# AI Healthcare Planner — Connected Dashboard

- Clean dashboard UI (no DEMO label)
- Tailwind v4, React, Vite
- Connects to FastAPI `/chat` and sends `{ message, session_id }`
- Persists `session_id` in localStorage so your backend can maintain state

## Run
```bash
npm install
npm run dev
# http://localhost:5173
```

## Backend
Defaults to same origin (`/chat`). If backend is elsewhere:
```bash
VITE_API_BASE=http://localhost:8000 npm run dev
```

Your FastAPI route (as shared) is compatible:
```py
@router.post("/chat")
async def chat(input: ChatInput, request: Request): ...
```
