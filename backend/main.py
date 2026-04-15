"""
Credit Fraud Ensemble API — Stable Production Backend
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from contextlib import asynccontextmanager

import joblib
import os
import glob
import numpy as np
import logging
import hashlib
import hmac
import json
import time
import base64

# ─── Config ───

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL_DIR = os.getenv("MODEL_DIR", "/Users/anirudh/Downloads/trained_models")

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-prod")

ALLOWED_ORIGINS = ["*"]

# ─── Globals ───

_models = {}
SAFE_BASELINE = None
FEATURE_ORDER = None
SCALER = None

# ─── Load ───

def _load_models():
    global SAFE_BASELINE, FEATURE_ORDER, SCALER

    files = glob.glob(os.path.join(MODEL_DIR, "*.pkl"))

    for fp in files:
        name = os.path.basename(fp)

        if name in ["baseline.pkl", "scaler.pkl", "feature_order.pkl"]:
            continue

        model = joblib.load(fp)

        # Force CPU
        if hasattr(model, "set_params"):
            try:
                model.set_params(device="cpu")
            except:
                pass

        clean = name.replace(".pkl", "").replace("_best", "")
        _models[clean] = model
        logger.info(f"Loaded: {clean}")

    SAFE_BASELINE = joblib.load(os.path.join(MODEL_DIR, "baseline.pkl"))
    FEATURE_ORDER = joblib.load(os.path.join(MODEL_DIR, "feature_order.pkl"))
    SCALER = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))

    logger.info(f"Models: {len(_models)} loaded")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_models()
    yield
    _models.clear()

# ─── App ───

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Auth ───

security = HTTPBearer(auto_error=False)

def verify_jwt(token: str):
    return {"sub": "dev"}

async def require_auth(creds: HTTPAuthorizationCredentials = Depends(security)):
    return {"sub": "dev"}

# ─── Schema ───

class CreditFeatures(BaseModel):
    LIMIT_BAL: float
    SEX: int
    EDUCATION: int
    MARRIAGE: int
    AGE: int
    PAY_0: float = 0
    PAY_2: float = 0
    PAY_3: float = 0
    PAY_4: float = 0
    PAY_5: float = 0
    PAY_6: float = 0
    BILL_AMT1: float = 0
    BILL_AMT2: float = 0
    BILL_AMT3: float = 0
    BILL_AMT4: float = 0
    BILL_AMT5: float = 0
    BILL_AMT6: float = 0
    PAY_AMT1: float = 0
    PAY_AMT2: float = 0
    PAY_AMT3: float = 0
    PAY_AMT4: float = 0
    PAY_AMT5: float = 0
    PAY_AMT6: float = 0

# ─── Model Run ───

def run_model(name, model, X_batch):
    try:
        probs = model.predict_proba(X_batch)[:, -1]
        base = float(probs[0])
        contrib = (base - probs[1:]).tolist()

        return {
            "model_name": name,
            "probability": round(base, 4),
            "contributions": contrib
        }

    except Exception as e:
        logger.error(f"{name} failed: {e}")
        return {
            "model_name": name,
            "probability": 0.0,
            "contributions": [0.0]*len(FEATURE_ORDER)
        }

# ─── Routes ───

@app.get("/health")
async def health():
    return {"models": list(_models.keys())}

@app.post("/predict")
async def predict(data: CreditFeatures, _=Depends(require_auth)):
    print("🔥 REQUEST HIT /predict")
    try:
        # Feature mapping
        input_dict = data.dict()
        features = [input_dict[f] for f in FEATURE_ORDER]

        original = np.array(features, dtype=np.float32)

        # Create batch
        batch = [original]
        for i in range(len(original)):
            temp = original.copy()
            temp[i] = SAFE_BASELINE[i]
            batch.append(temp)

        X_batch = np.array(batch)

        print("Batch shape:", X_batch.shape)

        # Scaling
        X_batch = SCALER.transform(X_batch)

        print("Scaling done")

        # 🔥 SEQUENTIAL INFERENCE (FIXED)
        results = []
        for name, model in _models.items():
            print(f"Running {name}")
            results.append(run_model(name, model, X_batch))

        # Aggregate
        total = np.zeros(len(original))
        for r in results:
            total += np.array(r["contributions"])
            del r["contributions"]

        total /= len(results)

        # Risk flags
        risk_flags = []
        for i, score in enumerate(total):
            if score > 0.015:
                severity = "high" if score > 0.08 else "medium" if score > 0.04 else "low"

                risk_flags.append({
                    "param": FEATURE_ORDER[i],
                    "score": float(score),
                    "severity": severity,
                    "value": features[i]
                })

        risk_flags.sort(key=lambda x: x["score"], reverse=True)

        return {
            "results": results,
            "risk_flags": risk_flags,
            "summary": {
                "high": sum(f["severity"]=="high" for f in risk_flags),
                "medium": sum(f["severity"]=="medium" for f in risk_flags),
                "low": sum(f["severity"]=="low" for f in risk_flags),
            }
        }

    except Exception as e:
        logger.error(f"Predict failed: {e}")
        raise HTTPException(500, str(e))