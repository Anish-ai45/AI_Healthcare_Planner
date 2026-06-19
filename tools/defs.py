import re, json, joblib
import pandas as pd
import numpy as np
from typing import List, Dict, Optional

from tools.schema import UserProfile, PlanRow
from tools.utils import usage_multiplier
from app.config import settings
from agent.nlp import ai_parse_user_profile, set_zip_map
from tools.model_loader import load_model

_model = load_model()

# === Features in the exact order your model expects ===
FEATURES = [
    "ZIP_code","State","Area","Age","Gender","Pre_existing_conditions",
    "Medication_usage_level","Existing_policy","Insurance_provider","Plan_metal_level",
    "Sum_assured_USD","Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
    "Claim_type","Claim_approval_rate","Approval_time_days","Network_hospitals",
    "Transparency_score","Customer_satisfaction_rating","Expected_annual_cost_USD"
]

_PLANS: Optional[pd.DataFrame] = None


# ---------- Load & Normalize Plan Store ----------
def load_plan_store(csv_path: str):
    """
    Load the plan store CSV, verify required columns,
    normalize dtypes, and build ZIP->STATE map for parser inference.
    """
    global _PLANS
    df = pd.read_csv(csv_path)

    required = {
        "State","ZIP_code","Insurance_provider","Plan_metal_level",
        "Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
        "Claim_approval_rate","Approval_time_days","Network_hospitals",
        "Transparency_score","Customer_satisfaction_rating","Sum_assured_USD",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"plan_store missing required columns: {missing}")

    # Normalize types
    df["State"] = df["State"].astype(str).str.upper()
    df["ZIP_code"] = (
        df["ZIP_code"].astype(str).str.extract(r"(\d{5})", expand=False)
        .fillna(df["ZIP_code"].astype(str))
    )

    for col in [
        "Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
        "Claim_approval_rate","Approval_time_days","Network_hospitals",
        "Transparency_score","Customer_satisfaction_rating","Sum_assured_USD",
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Build and register ZIP -> STATE map
    zmap = (
        df.dropna(subset=["ZIP_code","State"])
          .groupby("ZIP_code")["State"]
          .agg(lambda s: s.value_counts().idxmax())
          .to_dict()
    )
    set_zip_map(zmap)

    _PLANS = df
    print(f"✅ Loaded plan store: rows={len(_PLANS)}, cols={len(_PLANS.columns)}. ZIP→STATE entries={len(zmap)}")


# ---------- Utility: coerce dtypes for PlanRow ----------
def _coerce_plan_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce in-memory dtypes so PlanRow validation passes."""
    df = df.copy()
    for col in ["State", "ZIP_code", "Insurance_provider", "Plan_metal_level"]:
        if col in df.columns:
            df[col] = df[col].astype(str)

    num_cols = [
        "Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
        "Claim_approval_rate","Approval_time_days","Network_hospitals",
        "Transparency_score","Customer_satisfaction_rating","Sum_assured_USD",
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


# ---------- Plan Search with sensible back-offs ----------
def search_plans(query: Dict) -> List[PlanRow]:
    assert _PLANS is not None, "Plan store not loaded"
    df = _PLANS.copy()

    st    = query.get("State")
    zipq  = query.get("ZIP_code")
    metal = query.get("Metal_pref")
    prov  = query.get("Provider_pref")
    budg  = query.get("Budget_monthly_USD")

    # strict filters first
    if st:
        df = df[df.State.astype(str).str.upper() == str(st).upper()]
    if zipq:
        df = df[df.ZIP_code.astype(str) == str(zipq)]
    if metal:
        df = df[df.Plan_metal_level.astype(str).str.casefold() == str(metal).casefold()]
    if prov:
        df = df[df.Insurance_provider.astype(str).str.contains(str(prov), case=False, na=False)]
    if budg is not None:
        df = df[pd.to_numeric(df.Monthly_premium_USD, errors="coerce") <= float(budg)]

    # back-off if too few
    def need_more(d): return len(d) < 5
    if need_more(df) and budg is not None:
        df = _PLANS[_PLANS.Monthly_premium_USD <= float(budg)]
        if st:
            df = df[df.State.astype(str).str.upper() == str(st).upper()]
        if metal:
            df = df[df.Plan_metal_level.astype(str).str.casefold() == str(metal).casefold()]
    if need_more(df) and metal:
        df = _PLANS.copy()
        if st:
            df = df[df.State.astype(str).str.upper() == str(st).upper()]
        if budg is not None:
            df = df[df.Monthly_premium_USD <= float(budg)]

    df = df.sort_values(
        ["Network_hospitals","Customer_satisfaction_rating","Transparency_score"],
        ascending=False
    ).head(30)

    # Coerce dtypes & restrict to schema fields
    df = _coerce_plan_dtypes(df)
    plan_cols = list(PlanRow.model_fields.keys())  # pydantic v2
    df = df[plan_cols].copy()

    return [PlanRow(**rec) for rec in df.to_dict(orient="records")]


# ---------- Regex parser (fallback) ----------
def parse_user_profile(text: str) -> UserProfile:
    t = text.lower()
    u = UserProfile()

    if m := re.search(r"\b(\d{5})\b", t): u.ZIP_code = m.group(1)
    if m := re.search(r"\b(1[89]|[2-9]\d)\b", t): u.Age = int(m.group(1))

    # crude state detection
    us_states = ["ar","tx","ok","mo","ca","ny","il","ma","fl","wa","co","pa","oh","mi","ga","nc"]
    for st in us_states:
        if re.search(rf"\b{st}\b", t): u.State = st.upper()

    if "female" in t: u.Gender = "Female"
    if "male"   in t: u.Gender = "Male"

    conds = []
    for c in ["asthma","diabetes","hypertension","pcos","depression","anxiety","copd"]:
        if c in t: conds.append(c)
    u.Pre_existing_conditions = conds or None

    if any(w in t for w in ["daily","multiple meds","chronic"]): u.Medication_usage_level = "high"
    elif any(w in t for w in ["monthly","regular"]):             u.Medication_usage_level = "medium"
    elif any(w in t for w in ["rarely","occasional"]):           u.Medication_usage_level = "low"

    if "no insurance" in t or "uninsured" in t: u.Existing_policy = False
    if any(w in t for w in ["specialist","cardio","derm"]):      u.Claim_type = "specialist"

    if "silver"   in t: u.Metal_pref = "Silver"
    if "gold"     in t: u.Metal_pref = "Gold"
    if "bronze"   in t: u.Metal_pref = "Bronze"
    if "platinum" in t: u.Metal_pref = "Platinum"

    if m := re.search(r"\$\s?(\d{2,5})\s*/?\s*month", t): u.Budget_monthly_USD = float(m.group(1))
    return u


# ---------- Async AI-first parser ----------
import asyncio

async def parse_user_profile_ai_first(text: str) -> UserProfile:
    ai = await ai_parse_user_profile(text)
    return ai if ai is not None else parse_user_profile(text)


# ---------- Model Input Row Builder ----------
def _estimate_expected_cost(user: UserProfile, plan: PlanRow) -> float:
    u = usage_multiplier(user.Medication_usage_level)
    return float(
        12 * plan.Monthly_premium_USD +
        u * (plan.Deductible_USD * 0.6 + plan.Out_of_pocket_USD * 0.2)
    )

def _rows_for_model(user: UserProfile, plans: List[PlanRow]) -> pd.DataFrame:
    rows = []
    for p in plans:
        exp_cost = user.Expected_annual_cost_USD or _estimate_expected_cost(user, p)
        rows.append({
            "ZIP_code": user.ZIP_code,
            "State": user.State or "",
            "Area": user.Area,
            "Age": user.Age,
            "Gender": user.Gender,
            "Pre_existing_conditions": ",".join(user.Pre_existing_conditions) if user.Pre_existing_conditions else None,
            "Medication_usage_level": user.Medication_usage_level or "medium",
            "Existing_policy": False if user.Existing_policy is None else user.Existing_policy,
            "Insurance_provider": p.Insurance_provider,
            "Plan_metal_level": p.Plan_metal_level,
            "Sum_assured_USD": p.Sum_assured_USD,
            "Monthly_premium_USD": p.Monthly_premium_USD,
            "Deductible_USD": p.Deductible_USD,
            "Out_of_pocket_USD": p.Out_of_pocket_USD,
            "Claim_type": user.Claim_type,
            "Claim_approval_rate": p.Claim_approval_rate,
            "Approval_time_days": p.Approval_time_days,
            "Network_hospitals": p.Network_hospitals,
            "Transparency_score": p.Transparency_score,
            "Customer_satisfaction_rating": p.Customer_satisfaction_rating,
            "Expected_annual_cost_USD": exp_cost,
        })
    df = pd.DataFrame(rows)
    for col in FEATURES:
        if col not in df.columns:
            df[col] = np.nan
    return df[FEATURES]


# ---------- Scoring ----------
def score_plans(user: UserProfile, plans: List[PlanRow]) -> pd.DataFrame:
    if not plans:
        return pd.DataFrame(columns=list(PlanRow.model_fields.keys()) + ["plan_score"])

    X = _rows_for_model(user, plans)

    # Debug visibility
    print("\n================ MODEL INPUT DEBUG ================")
    print(f"Rows: {len(X)}   Columns: {list(X.columns)}")
    print(X.head(3))
    print("===================================================\n")

    if X.empty:
        print("⚠️  WARNING: Model input is empty — check filters or mapping logic.")
        return pd.DataFrame(columns=list(PlanRow.model_fields.keys()) + ["plan_score"])

    pred = _model.predict(X)
    out = pd.DataFrame([p.model_dump() for p in plans])
    out["plan_score"] = pred
    return out.sort_values("plan_score", ascending=False)


# ---------- Explanations ----------
def explain_choices(user: UserProfile, scored_df: pd.DataFrame) -> Dict:
    if scored_df.empty:
        return {"why_top": [], "tradeoffs": [], "assumptions": []}

    a = scored_df.iloc[0]
    why = [
        f"Lower expected annual cost for your {user.Medication_usage_level or 'medium'} usage.",
        f"Fast approvals (~{int(a['Approval_time_days'])} days) and strong network (~{int(a['Network_hospitals'])} hospitals).",
    ]

    trade = []
    if len(scored_df) > 1:
        b = scored_df.iloc[1]
        if float(a["Monthly_premium_USD"]) < float(b["Monthly_premium_USD"]):
            why.append("Lower monthly premium than the runner-up.")
        if float(a["Deductible_USD"]) > float(b["Deductible_USD"]):
            trade.append("Slightly higher deductible vs the runner-up.")

    assumptions = []
    if user.Expected_annual_cost_USD is None:
        assumptions.append("Estimated annual cost from premium + usage; update if your visits/meds differ.")
    if user.Metal_pref:
        assumptions.append(f"Honored your metal preference: {user.Metal_pref}.")

    return {"why_top": why[:3], "tradeoffs": trade[:2], "assumptions": assumptions[:2]}


# ---------- End-to-end helper (call this in your route) ----------
def recommend(user_json: Dict) -> Dict:
    """
    Orchestrates: (a) parse user, (b) search candidates, (c) score, (d) explain, (e) shape output.
    Purely sync; assume upstream already validated/filled user_json to match your schema.
    """
    assert _PLANS is not None, "Plan store not loaded"

    # Build UserProfile from incoming JSON (already shaped by your schema)
    user = UserProfile(**user_json["user_profile"])

    # Candidate plans
    plans = search_plans(user_json["user_profile"])

    # Score
    scored = score_plans(user, plans)

    # Top N
    topn = scored.head(5).copy() if not scored.empty else scored

    # Explanations
    explain = explain_choices(user, topn)

    # Shape response
    top_plans = []
    for _, r in topn.iterrows():
        top_plans.append({
            "Insurance_provider": r["Insurance_provider"],
            "Plan_metal_level": r["Plan_metal_level"],
            "Monthly_premium_USD": float(r["Monthly_premium_USD"]),
            "Deductible_USD": float(r["Deductible_USD"]),
            "Out_of_pocket_USD": float(r["Out_of_pocket_USD"]),
            "Claim_approval_rate": float(r["Claim_approval_rate"]),
            "Approval_time_days": int(r["Approval_time_days"]),
            "Network_hospitals": int(r["Network_hospitals"]),
            "Transparency_score": float(r["Transparency_score"]),
            "Customer_satisfaction_rating": float(r["Customer_satisfaction_rating"]),
            "Sum_assured_USD": float(r["Sum_assured_USD"]),
            "plan_score": float(r["plan_score"]),
        })

    return {
        "user_profile": user_json["user_profile"],
        "top_plans": top_plans,
        "explanation": explain,
    }
