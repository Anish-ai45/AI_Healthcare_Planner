from agent.agent import run_agent

def test_agent_happy_path():
    result = run_agent("I'm 35 male in AR 72801, diabetes, prefer silver under $350/month.")
    assert "top_plans" in result
    assert len(result["top_plans"]) >= 1
