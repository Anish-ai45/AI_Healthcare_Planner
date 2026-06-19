# tools/model_loader.py
import sys
import numpy as np

# --- Robust NumPy pickle compatibility shim -------------------------------
# Older pickles reference: numpy.random._mt19937.MT19937
# Newer NumPy exposes BitGenerators under: numpy.random._bit_generator
try:
    import numpy.random._bit_generator as _bg  # NumPy 1.26.x module with MT19937, PCG64, etc.
    # Alias the entire legacy module name to the current one
    sys.modules.setdefault("numpy.random._mt19937", _bg)
except Exception as e:
    print(f"[WARN] Could not alias numpy.random._mt19937 → _bit_generator: {e}")
# --------------------------------------------------------------------------

import joblib
from app.config import settings

class HybridEnsemble:
    def __init__(self, gb_pipe, rf_pipe, w_gb=0.6, w_rf=0.4):
        self.gb = gb_pipe
        self.rf = rf_pipe
        self.w_gb = float(w_gb)
        self.w_rf = float(w_rf)

    def predict(self, X):
        p_gb = self.gb.predict(X)
        p_rf = self.rf.predict(X)
        return self.w_gb * p_gb + self.w_rf * p_rf

def load_model():
    print(f"🔍 Loading model from: {settings.MODEL_PATH}")
    bundle = joblib.load(settings.MODEL_PATH)

    if hasattr(bundle, "predict"):
        print("✅ Loaded a single pipeline/estimator.")
        return bundle

    if isinstance(bundle, dict):
        gb = bundle.get("pipeline_gb") or bundle.get("GradientBoostingRegressor") or bundle.get("gb_model")
        rf = bundle.get("pipeline_rf") or bundle.get("RandomForestRegressor")   or bundle.get("rf_model")
        arts = bundle.get("artifacts", {}) or bundle.get("weights", {})
        w_gb = float(arts.get("w_gb", arts.get("W_GB", 0.6)))
        w_rf = float(arts.get("w_rf", arts.get("W_RF", 0.4)))
        if gb is None or rf is None:
            raise ValueError("Model bundle missing 'pipeline_gb' or 'pipeline_rf'.")
        print(f"✅ Loaded ensemble with weights: GB={w_gb}, RF={w_rf}")
        return HybridEnsemble(gb, rf, w_gb=w_gb, w_rf=w_rf)

    raise ValueError("Unsupported model file format: cannot find predict() or ensemble members")
