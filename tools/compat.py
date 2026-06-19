# tools/compat.py
import pandas as pd

FEATURES = [
    "ZIP_code","State","Area","Age","Gender","Pre_existing_conditions",
    "Medication_usage_level","Existing_policy","Insurance_provider","Plan_metal_level",
    "Sum_assured_USD","Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
    "Claim_type","Claim_approval_rate","Approval_time_days","Network_hospitals",
    "Transparency_score","Customer_satisfaction_rating","Expected_annual_cost_USD"
]

def coerce_for_model(df_in: pd.DataFrame) -> pd.DataFrame:
    """
    Non-destructive normalization used right before model.predict().
    The source CSV/dataframes are never modified in place.
    """
    df = df_in.copy()

    # Types
    if "ZIP_code" in df:
        # keep as string for categorical encoders/consistent dtypes
        df["ZIP_code"] = df["ZIP_code"].astype(str)

    if "Existing_policy" in df:
        # Accept Yes/No/True/False/1/0 and map to boolean
        df["Existing_policy"] = (
            df["Existing_policy"].astype(str).str.strip().str.lower()
            .map({"yes": True, "true": True, "1": True, "no": False, "false": False, "0": False})
            .fillna(False)
        )

    # Scales
    if "Customer_satisfaction_rating" in df:
        # If values look like 1–5, scale to 0–1 at runtime.
        df["Customer_satisfaction_rating"] = df["Customer_satisfaction_rating"].astype(float)
        mask = df["Customer_satisfaction_rating"] > 1.0
        df.loc[mask, "Customer_satisfaction_rating"] = df.loc[mask, "Customer_satisfaction_rating"] / 5.0

    # Ensure all expected columns exist (fill with NA)
    for col in FEATURES:
        if col not in df.columns:
            df[col] = pd.NA

    return df[FEATURES]
