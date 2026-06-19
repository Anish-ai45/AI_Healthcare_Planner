# agent/nlp.py
import os
import json
import httpx
import re
from typing import Dict, Any, Optional, List
from pydantic import ValidationError
from tools.schema import UserProfile

# =========================
# ZIP -> STATE (optional)
# =========================
_ZIP_TO_STATE: Dict[str, str] = {}

def set_zip_map(zip_to_state: Dict[str, str]):  # call this from your plan store loader if available
    """Inject a 5-digit ZIP -> 2-letter state map, e.g. {'72801': 'AR'}"""
    global _ZIP_TO_STATE
    _ZIP_TO_STATE = zip_to_state or {}

def _infer_state_from_zip(zip_code: Optional[str]) -> Optional[str]:
    if not zip_code:
        return None
    return _ZIP_TO_STATE.get(str(zip_code)[:5])


# =========================
# Prompt & few-shots
# =========================
SYSTEM = (
    "You are a strict information extractor for healthcare insurance intents. "
    "Return ONLY compact JSON matching this schema keys exactly and nothing else:\n"
    "{"
    "\"ZIP_code\": string|null,"
    "\"State\": string|null,"
    "\"Area\": string|null,"
    "\"Age\": number|null,"
    "\"Gender\": \"Male\"|\"Female\"|null,"
    "\"Pre_existing_conditions\": array|null,"
    "\"Medication_usage_level\": \"low\"|\"medium\"|\"high\"|null,"
    "\"Existing_policy\": boolean|null,"
    "\"Claim_type\": string|null,"
    "\"Sum_assured_USD\": number|null,"
    "\"Expected_annual_cost_USD\": number|null,"
    "\"Budget_monthly_USD\": number|null,"
    "\"Provider_pref\": string|null,"
    "\"Metal_pref\": \"Bronze\"|\"Silver\"|\"Gold\"|\"Platinum\"|null,"
    "\"Addons\": array|null"
    "}\n"
    "Rules:\n"
    "- If text says 'female' or synonyms, set Gender=\"Female\". If 'male', set \"Male\". "
    "  If unspecified, return null (do NOT assume a gender).\n"
    "- Detect ancillary coverage requests like dental/vision and put them in Addons (e.g., [\"dental\"])."
)

FEW_SHOTS = [
    {
        "user": "I'm 30 in AR 72801, asthma, prefer silver under $350/month.",
        "json": {
            "ZIP_code": "72801", "State": "AR", "Area": None, "Age": 30, "Gender": None,
            "Pre_existing_conditions": ["asthma"], "Medication_usage_level": "medium",
            "Existing_policy": None, "Claim_type": None, "Sum_assured_USD": None,
            "Expected_annual_cost_USD": None, "Budget_monthly_USD": 350,
            "Provider_pref": None, "Metal_pref": "Silver", "Addons": None
        }
    },
    {
        "user": "female, 41, New York 10001. I see a cardiologist often. gold plan, Aetna if possible.",
        "json": {
            "ZIP_code": "10001", "State": "NY", "Area": None, "Age": 41, "Gender": "Female",
            "Pre_existing_conditions": None, "Medication_usage_level": "high",
            "Existing_policy": None, "Claim_type": "specialist", "Sum_assured_USD": None,
            "Expected_annual_cost_USD": None, "Budget_monthly_USD": None,
            "Provider_pref": "Aetna", "Metal_pref": "Gold", "Addons": None
        }
    },
    {
        "user": "I’m 32 female in 72801 with diabetes. Prefer Silver under $400/month. Monthly meds. I also need dental.",
        "json": {
            "ZIP_code": "72801", "State": "AR", "Area": None, "Age": 32, "Gender": "Female",
            "Pre_existing_conditions": ["diabetes"], "Medication_usage_level": "medium",
            "Existing_policy": None, "Claim_type": None, "Sum_assured_USD": None,
            "Expected_annual_cost_USD": None, "Budget_monthly_USD": 400,
            "Provider_pref": None, "Metal_pref": "Silver", "Addons": ["dental"]
        }
    },
]

# =========================
# Deterministic extractors
# =========================
_ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")
_AGE_RE = re.compile(
    r"\b(?:i['’]?m|i am|age(?: is)?|aged?)\s*(\d{1,2})\b|\b(\d{1,2})\s*(?:yo|y/o|yrs?|years?\s*old)\b",
    re.I
)
_BUDGET_RE = re.compile(
    r"(?:under\s*\$?\s*([\d,]+(?:\.\d+)?)\s*/?\s*(?:mo|month|monthly)|"
    r"\$?\s*([\d,]+(?:\.\d+)?)\s*/?\s*(?:per\s*)?(?:mo|month|monthly)|"
    r"budget\s*(?:is|:)?\s*\$?\s*([\d,]+(?:\.\d+)?))",
    re.I
)
_METAL_RE = re.compile(r"\b(bronze|silver|gold|platinum)\b", re.I)

# Condition lexicon (lightweight); add as needed
_BASE_CONDITIONS = {
    "diabetes","asthma","hypertension","copd","cancer","thyroid","pcos","migraine",
    "back pain","neck pain","knee pain","arthritis","depression","anxiety",
}
# Negation cues
_NEG_CUES = re.compile(r"\b(no|not|without|don'?t have|do not have|free of)\b", re.I)

_GENDER_PAT_F = re.compile(r"\b(female|woman|women|lady)\b", re.I)
_GENDER_PAT_M = re.compile(r"\b(male|man|men|gentleman)\b", re.I)

def _clean_money(num_str: str) -> Optional[float]:
    try:
        return float(num_str.replace(",", ""))
    except Exception:
        return None

def _extract_zip(text: str) -> Optional[str]:
    m = _ZIP_RE.search(text)
    return m.group(1) if m else None

def _extract_age(text: str) -> Optional[int]:
    m = _AGE_RE.search(text)
    if not m:
        return None
    g = m.group(1) or m.group(2)
    try:
        age = int(g)
        return 0 < age < 120 and age or None
    except Exception:
        return None

def _extract_budget(text: str) -> Optional[float]:
    m = _BUDGET_RE.search(text)
    if not m: return None
    for i in (1, 2, 3):
        if m.group(i):
            return _clean_money(m.group(i))
    return None

def _extract_metal(text: str) -> Optional[str]:
    m = _METAL_RE.search(text)
    if not m: return None
    return {"bronze":"Bronze","silver":"Silver","gold":"Gold","platinum":"Platinum"}[m.group(1).lower()]

def _gender_from_text(text: str) -> Optional[str]:
    if _GENDER_PAT_F.search(text): return "Female"
    if _GENDER_PAT_M.search(text): return "Male"
    return None

def _addons_from_text(text: str) -> List[str]:
    t = text.lower()
    addons: List[str] = []
    if "dental" in t: addons.append("dental")
    if "vision" in t: addons.append("vision")
    return addons

# --------- Improved condition extraction ---------
# We detect explicit phrases like "with X, Y and Z", plus lexicon hits.
# If the user explicitly lists conditions/symptoms, we RETURN THAT LIST (override),
# otherwise we return None (so upstream can keep previous state if desired).

_WITH_PHRASE_RE = re.compile(
    r"\bwith\b\s+([a-z0-9 ,/&\-]+?)(?:[.?!;]|$)", re.I
)
_AND_SPLIT_RE = re.compile(r"\s*(?:,|and|&|/)\s*", re.I)

def _normalize_condition_token(tok: str) -> Optional[str]:
    t = tok.strip().lower()
    if not t: return None
    # basic cleanup
    t = re.sub(r"[^a-z0-9\s\-]", "", t).strip()
    # unify synonyms
    if t == "bp": t = "hypertension"
    # collapse spaces
    t = re.sub(r"\s+", " ", t)
    return t or None

def _extract_condition_phrase_list(text: str) -> Optional[List[str]]:
    """
    Returns a concrete list if user explicitly names conditions/symptoms after 'with ...'
    Handles negations like 'with no diabetes' -> []
    """
    m = _WITH_PHRASE_RE.search(text)
    if not m:
        return None
    phrase = m.group(1).strip()

    # If the phrase has a negation cue, treat as empty explicit list
    if _NEG_CUES.search(phrase):
        return []

    # Split tokens by commas/and/&/slashes
    raw_tokens = _AND_SPLIT_RE.split(phrase)
    toks: List[str] = []
    for tok in raw_tokens:
        norm = _normalize_condition_token(tok)
        if not norm: continue
        # keep short relevant tokens, skip generic words
        if norm in {"a","an","the","of","in","on","for","to","with","and","or","pain"}:
            continue
        # Try to keep useful bigrams like "neck pain"
        # If this token is a body part and next token is 'pain', the regex split may have broken it.
        toks.append(norm)

    # Join “neck” + “pain” if they appeared split
    # (light heuristic: if 'neck' present and not 'neck pain', add 'neck pain')
    joined = set(toks)
    if "neck" in joined and "neck pain" not in joined:
        joined.add("neck pain")
    if "back" in joined and "back pain" not in joined:
        joined.add("back pain")
    if "knee" in joined and "knee pain" not in joined:
        joined.add("knee pain")

    # Filter to plausible/known conditions OR keep explicit pain phrases
    keep: List[str] = []
    for c in joined:
        if c in _BASE_CONDITIONS:
            keep.append(c)
        elif c.endswith(" pain"):
            keep.append(c)

    return sorted(set(keep))

def _extract_conditions(text: str) -> Optional[List[str]]:
    """
    Priority:
      1) If user explicitly lists conditions after 'with ...', return THAT list (can be empty).
      2) Else detect from lexicon in free text; if found, return list. Else None.
    """
    # 1) explicit phrase
    explicit = _extract_condition_phrase_list(text)
    if explicit is not None:
        return explicit  # may be [] to explicitly clear conditions

    # 2) lexicon hits in free text
    t = text.lower()
    found = set()
    for w in _BASE_CONDITIONS:
        if re.search(rf"\b{re.escape(w)}\b", t):
            found.add(w)
    # normalize synonyms
    if "bp" in found:
        found.remove("bp")
        found.add("hypertension")
    return sorted(found) if found else None

def _med_usage_from_text(text: str) -> Optional[str]:
    t = text.lower()
    if any(k in t for k in ["daily meds", "take daily", "multiple meds", "insulin"]):
        return "high"
    if any(k in t for k in ["monthly meds", "refill monthly", "regular meds"]):
        return "medium"
    if any(k in t for k in ["rarely take meds", "occasional meds", "seldom meds"]):
        return "low"
    return None

def _merge_fill_and_override(raw: Dict[str, Any], text: str) -> Dict[str, Any]:
    """
    Fill missing fields; for conditions:
      - If user explicitly names new conditions/symptoms, REPLACE existing list.
      - If user explicitly negates (e.g., 'with no diabetes'), set empty list.
      - Else, if we detect conditions implicitly, fill if missing.
    """
    # ZIP
    if not raw.get("ZIP_code"):
        raw["ZIP_code"] = _extract_zip(text)

    # State from map if not provided
    if not raw.get("State"):
        z = raw.get("ZIP_code")
        s = _infer_state_from_zip(z)
        if s:
            raw["State"] = s

    # Age
    if not raw.get("Age"):
        raw["Age"] = _extract_age(text)

    # Budget
    if not raw.get("Budget_monthly_USD"):
        raw["Budget_monthly_USD"] = _extract_budget(text)

    # Metal
    if not raw.get("Metal_pref"):
        raw["Metal_pref"] = _extract_metal(text)

    # Gender — explicit text overrides LLM (never default)
    g_hint = _gender_from_text(text)
    if g_hint:
        raw["Gender"] = g_hint

    # Medication usage — fill only if missing
    if not raw.get("Medication_usage_level"):
        mu = _med_usage_from_text(text)
        if mu:
            raw["Medication_usage_level"] = mu

    # CONDITIONS — replace when explicit; otherwise fill if empty
    explicit_conditions = _extract_conditions(text)
    if explicit_conditions is not None:
        # Explicit list (may be empty) replaces whatever the LLM returned
        raw["Pre_existing_conditions"] = explicit_conditions or None
    else:
        # No explicit; try implicit only if missing
        if not raw.get("Pre_existing_conditions"):
            implicit = _extract_conditions(text)
            if implicit:
                raw["Pre_existing_conditions"] = implicit

    # Addons — union with LLM output (safe to union)
    addons = _addons_from_text(text)
    if addons:
        existing = {str(a).strip().lower() for a in (raw.get("Addons") or []) if str(a).strip()}
        raw["Addons"] = sorted(existing.union(addons)) or None

    return raw


# =========================
# Normalization
# =========================
def _post_process(d: Dict[str, Any]) -> Dict[str, Any]:
    # ZIP normalize to 5 digits
    if d.get("ZIP_code"):
        m = re.search(r"(\d{5})", str(d["ZIP_code"]))
        d["ZIP_code"] = m.group(1) if m else str(d["ZIP_code"])

    # State upper-2 or infer from ZIP
    if d.get("State"):
        d["State"] = str(d["State"]).upper()[:2]
    if not d.get("State"):
        s = _infer_state_from_zip(d.get("ZIP_code"))
        if s:
            d["State"] = s

    # Default med usage = medium if missing
    if not d.get("Medication_usage_level"):
        d["Medication_usage_level"] = "medium"

    # Metal normalize
    mp = d.get("Metal_pref")
    if isinstance(mp, str):
        mp_low = mp.strip().lower()
        d["Metal_pref"] = {"bronze": "Bronze", "silver": "Silver", "gold": "Gold", "platinum": "Platinum"}.get(mp_low, None)

    # Gender normalize (no default)
    g = d.get("Gender")
    if isinstance(g, str):
        g_low = g.strip().lower()
        d["Gender"] = "Male" if g_low == "male" else ("Female" if g_low == "female" else None)

    # Coerce numeric strings
    for k in ["Age", "Sum_assured_USD", "Expected_annual_cost_USD", "Budget_monthly_USD"]:
        if d.get(k) is not None:
            try:
                d[k] = float(d[k]) if k != "Age" else int(float(d[k]))
            except Exception:
                d[k] = None

    # Conditions: ensure list or None
    pec = d.get("Pre_existing_conditions")
    if isinstance(pec, str):
        d["Pre_existing_conditions"] = [s.strip() for s in pec.split(",") if s.strip()]

    # Addons: ensure list lowercased or None
    addons = d.get("Addons")
    if isinstance(addons, str):
        d["Addons"] = [s.strip().lower() for s in addons.split(",") if s.strip()]
    elif isinstance(addons, list):
        d["Addons"] = [str(s).strip().lower() for s in addons if str(s).strip()]
    else:
        d["Addons"] = None

    return d


# =========================
# Main API
# =========================
async def ai_parse_user_profile(text: str) -> Optional[UserProfile]:
    """
    Parse the free-text message into a UserProfile.
    1) Ask LLM for structured JSON with strict schema.
    2) Normalize.
    3) Deterministically fill/override from explicit user text (including REPLACING conditions).
    """
    api_key = os.getenv("OPENAI_API_KEY")

    # Fallback: deterministic-only if no LLM
    if not api_key:
        base = {
            "ZIP_code": _extract_zip(text),
            "State": None,
            "Area": None,
            "Age": _extract_age(text),
            "Gender": _gender_from_text(text),
            "Pre_existing_conditions": _extract_conditions(text),  # may be [], treated as None below
            "Medication_usage_level": _med_usage_from_text(text) or "medium",
            "Existing_policy": None,
            "Claim_type": None,
            "Sum_assured_USD": None,
            "Expected_annual_cost_USD": None,
            "Budget_monthly_USD": _extract_budget(text),
            "Provider_pref": None,
            "Metal_pref": _extract_metal(text),
            "Addons": _addons_from_text(text) or None,
        }
        base["Pre_existing_conditions"] = base["Pre_existing_conditions"] or None
        base["State"] = base["State"] or _infer_state_from_zip(base["ZIP_code"])
        try:
            return UserProfile(**_post_process(base))
        except ValidationError:
            return None

    # Build few-shot messages
    messages = [{"role": "system", "content": SYSTEM}]
    for ex in FEW_SHOTS:
        messages.append({"role": "user", "content": ex["user"]})
        messages.append({"role": "assistant", "content": json.dumps(ex["json"], separators=(",", ":"))})
    messages.append({"role": "user", "content": text})

    url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": messages, "temperature": 0, "response_format": {"type": "json_object"}}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            content = data["choices"][0]["message"]["content"]
            raw = json.loads(content)

            # 1) normalize LLM output
            raw = _post_process(raw)
            # 2) deterministically fill/override (including REPLACING conditions when explicit)
            raw = _merge_fill_and_override(raw, text)

            try:
                return UserProfile(**raw)
            except ValidationError:
                return None
    except Exception:
        return None
