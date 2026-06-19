# backend/app/services/nlp_parser_llm.py
from __future__ import annotations

from typing import Any, Dict, List

from app.llm_client import extract_profile_with_llm


def _normalize_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    # if LLM gave a comma-separated string
    return [v.strip() for v in str(value).split(",") if v.strip()]


def parse_user_text(text: str) -> Dict[str, Any]:
    """
    Use an LLM agent to parse user free-text into the same
    schema we used before for the joblib predictor.
    """

    data = extract_profile_with_llm(text)

    profile: Dict[str, Any] = {
        "ZIP_code": data.get("ZIP_code"),
        "Age": data.get("Age"),
        "Gender": data.get("Gender"),
        "Pre_existing_conditions": _normalize_list(
            data.get("Pre_existing_conditions")
        ),
        "Medication_usage_level": data.get("Medication_usage_level"),
        "Budget_monthly_USD": data.get("Budget_monthly_USD"),
        "Metal_pref": data.get("Metal_pref"),
        "Addons": _normalize_list(data.get("Addons")),
        # keep original text for debugging / future explanation
        "raw_text": text,
    }

    return profile
