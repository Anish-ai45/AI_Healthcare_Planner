from pydantic import BaseModel, conint, confloat
from typing import Optional, List


class UserProfile(BaseModel):
    # Location
    ZIP_code: Optional[str] = None
    State: Optional[str] = None
    Area: Optional[str] = None

    # Demographics
    Age: Optional[int] = None
    Gender: Optional[str] = None  # "Male" | "Female" | None

    # Health / usage
    Pre_existing_conditions: Optional[List[str]] = None
    Medication_usage_level: Optional[str] = None  # "low" | "medium" | "high" | None

    # Policy context
    Existing_policy: Optional[bool] = None
    Claim_type: Optional[str] = None

    # Financials
    Sum_assured_USD: Optional[float] = None
    Expected_annual_cost_USD: Optional[float] = None
    Budget_monthly_USD: Optional[float] = None

    # Plan preferences
    Provider_pref: Optional[str] = None
    Metal_pref: Optional[str] = None  # "Bronze" | "Silver" | "Gold" | "Platinum" | None

    # NEW: ancillary preferences (e.g., dental, vision)
    Addons: Optional[List[str]] = None

    model_config = {
        "extra": "ignore"  # don't break if upstream sends unknown keys
    }


class PlanRow(BaseModel):
    State: str
    ZIP_code: str
    Insurance_provider: str
    Plan_metal_level: str
    Monthly_premium_USD: float
    Deductible_USD: float
    Out_of_pocket_USD: float
    Claim_approval_rate: float
    Approval_time_days: int
    Network_hospitals: int
    Transparency_score: float
    Customer_satisfaction_rating: float
    Sum_assured_USD: float
