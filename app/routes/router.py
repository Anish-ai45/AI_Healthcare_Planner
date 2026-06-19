# app/routes/router.py
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agent.agent import run_agent  # if unused you can remove this import
from tools.defs import parse_user_profile_ai_first, recommend
from utils.session_store import SessionStore  # simple dict or Redis-backed store

router = APIRouter(prefix="", tags=["chat"])
store = SessionStore()


class ChatInput(BaseModel):
    message: str
    session_id: str | None = None  # so frontend can reuse the same session


@router.post("/chat")
async def chat(input: ChatInput, request: Request):
    """
    Natural-language chat endpoint.

    Flow:
    1) Take free-text 'message' from user.
    2) Use LLM/regex hybrid (parse_user_profile_ai_first) to extract a UserProfile.
    3) Merge parsed profile into session-level user_profile.
    4) Call recommend(session) which should use your joblib model.
    5) Return:
       - parsed_profile: what we extracted from THIS message
       - user_profile: full merged profile in the session
       - recommendation fields (from recommend(...))
    """
    try:
        # 1️⃣ create or fetch session
        session_id = input.session_id or request.client.host
        session = store.get(session_id, {"user_profile": {}})

        # 2️⃣ get user message
        user_message = input.message.strip()
        if not user_message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        # 3️⃣ parse message with your AI/regex hybrid
        parsed = await parse_user_profile_ai_first(user_message)
        parsed_dict = parsed.model_dump(exclude_none=True)

        # 4️⃣ merge into existing profile
        session["user_profile"].update(parsed_dict)
        store.set(session_id, session)

        # 5️⃣ get recommendation (this should use your joblib model internally)
        rec = recommend(session)  # e.g., {"top_plans": [...], "explanation": {...}, ...}

        # 6️⃣ enrich response with friendly message + parsed + full profile
        response = {
            **rec,
            "message": (
                f"Got it — updating your preferences with: {parsed_dict}. "
                f"Here are your current best plans."
            ),
            # just this message
            "parsed_profile": parsed_dict,
            # accumulated profile over the whole session (what you'll show on UI as 'final profile')
            "user_profile": session["user_profile"],
            # raw user message if you want to show history
            "user_message": user_message,
            "session_id": session_id,
        }

        return response

    except HTTPException:
        # re-raise explicit HTTP errors
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
