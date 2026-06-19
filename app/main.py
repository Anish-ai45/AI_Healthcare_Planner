from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.router import router as router

app = FastAPI(title="AI Agent — Healthcare Recommender")

# Development CORS: allow the Vite dev server origin so the frontend can call the API.
# In production you should restrict this to your real frontend origin(s).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
