def usage_multiplier(level: str | None) -> float:
    return {"low": 0.2, "medium": 0.5, "high": 0.9}.get((level or "medium").lower(), 0.5)
