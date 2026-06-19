import json
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scipy.stats import pearsonr, spearmanr

# -------- model schema you shared --------
FEATURE_COLS = [
    "ZIP_code","State","Area","Age","Gender","Pre_existing_conditions","Medication_usage_level",
    "Existing_policy","Insurance_provider","Plan_metal_level","Sum_assured_USD","Monthly_premium_USD",
    "Deductible_USD","Out_of_pocket_USD","Claim_type","Claim_approval_rate","Approval_time_days",
    "Network_hospitals","Transparency_score","Customer_satisfaction_rating","Expected_annual_cost_USD",
]
TARGET_COL = "plan_score"   # only used if present

DATA_PATH  = Path("data/us_healthcare_recommendation_dataset.csv")
MODEL_PATH = Path("models/hybrid_healthcare_recommender.joblib")
OUT_PRED_CSV = Path("data/preds_20pct.csv")
OUT_METRICS  = Path("metrics_regression_20pct.json")

# ---- load 20% sample ----
if not DATA_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")
df = pd.read_csv(DATA_PATH)
print(f"Dataset shape: {df.shape}")

missing = [c for c in FEATURE_COLS if c not in df.columns]
if missing:
    raise ValueError(f"Missing required feature columns: {missing}")

df_sample = df.sample(frac=0.20, random_state=42).reset_index(drop=True)
print(f"Using 20% sample: {df_sample.shape}")

# ---- coerce numeric-ish fields; stringify list-y field if needed ----
numeric_like = [
    "Age","Sum_assured_USD","Monthly_premium_USD","Deductible_USD","Out_of_pocket_USD",
    "Claim_approval_rate","Approval_time_days","Network_hospitals","Transparency_score",
    "Customer_satisfaction_rating","Expected_annual_cost_USD"
]
for col in numeric_like:
    if col in df_sample.columns:
        df_sample[col] = pd.to_numeric(df_sample[col], errors="coerce")

if "Pre_existing_conditions" in df_sample.columns:
    df_sample["Pre_existing_conditions"] = df_sample["Pre_existing_conditions"].apply(
        lambda x: json.dumps(x) if isinstance(x, (list, dict)) else x
    )

X = df_sample[FEATURE_COLS].copy()

# ---- load model & predict ----
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
model = joblib.load(MODEL_PATH)

y_pred = model.predict(X).astype(float)
df_out = df_sample.copy()
df_out["plan_score_pred"] = y_pred

# ---- if target exists, compute metrics; else just save predictions ----
metrics = None
if TARGET_COL in df_sample.columns:
    y_true = pd.to_numeric(df_sample[TARGET_COL], errors="coerce").values.astype(float)
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    y_true, y_pred_valid = y_true[mask], y_pred[mask]

    mae  = float(mean_absolute_error(y_true, y_pred_valid))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred_valid)))
    r2   = float(r2_score(y_true, y_pred_valid))

    def corr_safe(a, b, fn):
        try:
            c, p = fn(a, b)
            return float(c), float(p)
        except Exception:
            return float("nan"), float("nan")

    pearson_r, pearson_p   = corr_safe(y_true, y_pred_valid, pearsonr)
    spearman_r, spearman_p = corr_safe(y_true, y_pred_valid, spearmanr)

    metrics = {
        "n_samples": int(len(y_true)),
        "MAE": mae, "RMSE": rmse, "R2": r2,
        "Pearson_r": pearson_r, "Pearson_p": pearson_p,
        "Spearman_r": spearman_r, "Spearman_p": spearman_p,
    }
    print("\n=== Regression Metrics (20% sample) ===")
    for k, v in metrics.items():
        print(f"{k:11s}: {v}")

    OUT_METRICS.write_text(json.dumps(metrics, indent=2))
    print(f"\nSaved metrics -> {OUT_METRICS.resolve()}")

# ---- always save predictions for inspection ----
OUT_PRED_CSV.parent.mkdir(parents=True, exist_ok=True)
df_out.to_csv(OUT_PRED_CSV, index=False)
print(f"Saved predictions -> {OUT_PRED_CSV.resolve()}")

if metrics is None:
    print("\n(No ground-truth 'plan_score' in this CSV, so metrics were skipped.)")
    print("Next step: join these predictions with a labels file that contains plan_score, then re-run.")
