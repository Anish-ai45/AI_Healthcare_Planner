# agent/agent.py
from tools.defs import (
    load_plan_store, search_plans, score_plans, explain_choices,
    parse_user_profile_ai_first,  # NEW
)
from app.config import settings

# Load catalog once
load_plan_store(settings.PLAN_STORE)

async def run_agent(user_text: str):
    # 1) AI-first parse (falls back to regex)
    user_profile = await parse_user_profile_ai_first(user_text)

    # 2) Candidate plans
    plans = search_plans(user_profile.model_dump())

    # 3) Score
    scored = score_plans(user_profile, plans)

    # 4) Explain
    explanation = explain_choices(user_profile, scored)

    return {
        "user_profile": user_profile.model_dump(),
        "top_plans": scored.head(5).to_dict(orient="records"),
        "explanation": explanation
    }
