from tools.defs import parse_user_profile, load_plan_store, search_plans, score_plans

def setup_module():
    load_plan_store("tools/plan_store.csv")

def test_model_smoke():
    user = parse_user_profile("I am 29 female in AR 72801 with asthma, prefer silver under $300/month.")
    plans = search_plans(user.model_dump())
    scores = score_plans(user, plans)
    assert len(scores) > 0
    assert "plan_score" in scores.columns
