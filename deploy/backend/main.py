"""
Credit Fraud Ensemble API — Production Backend
Features: JWT auth, parallel model inference, CORS, graceful fallback.
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
import pickle
import os
import glob
import numpy as np
import logging
import math
import asyncio
import hashlib
import hmac
import json
import time
import base64

# ─── Config ───

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MODEL_DIR = os.getenv("MODEL_DIR", "/Users/anirudh/Downloads/trained_models")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-prod")
JWT_EXPIRY_SECONDS = int(os.getenv("JWT_EXPIRY_SECONDS", "3600"))

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")

# ─── Model Registry (loaded once) ───

_models: dict = {}
_mocked: set = set()


def _load_models():
    """Load all .pkl models from MODEL_DIR. Non-loadable models are marked as mocked."""
    pkl_files = glob.glob(os.path.join(MODEL_DIR, "*.pkl"))
    for fp in pkl_files:
        name = os.path.basename(fp).replace(".pkl", "")
        try:
            with open(fp, "rb") as f:
                _models[name] = pickle.load(f)
            logger.info("Loaded model: %s", name)
        except Exception as exc:
            logger.warning("Cannot load %s — will mock: %s", name, exc)
            _mocked.add(name)
    logger.info("Registry: %d loaded, %d mocked", len(_models), len(_mocked))


# ─── Lifespan ───

@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_models()
    yield
    _models.clear()
    _mocked.clear()


# ─── App ───

app = FastAPI(title="Credit Fraud Ensemble API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)


# ─── Simple JWT helpers (no pyjwt dependency) ───

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    s += "=" * (4 - len(s) % 4)
    return base64.urlsafe_b64decode(s)


def create_jwt(payload: dict) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    h = _b64url_encode(json.dumps(header).encode())
    payload["exp"] = int(time.time()) + JWT_EXPIRY_SECONDS
    p = _b64url_encode(json.dumps(payload).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url_encode(sig)}"


def verify_jwt(token: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token")
    h, p, s = parts
    expected_sig = hmac.new(JWT_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    actual_sig = _b64url_decode(s)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid signature")
    payload = json.loads(_b64url_decode(p))
    if payload.get("exp", 0) < time.time():
        raise ValueError("Token expired")
    return payload


# ─── Auth dependency ───

security = HTTPBearer(auto_error=False)


async def require_auth(creds: HTTPAuthorizationCredentials = Depends(security)):
    """
    If JWT_SECRET is the dev default, allow unauthenticated requests (local dev).
    Otherwise, enforce a valid JWT Bearer token.
    """
    if JWT_SECRET == "dev-secret-change-in-prod":
        return {"sub": "dev-user"}
    if creds is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    try:
        return verify_jwt(creds.credentials)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


# ─── Schemas ───

class CreditFeatures(BaseModel):
    LIMIT_BAL: float = Field(..., description="Credit limit")
    SEX: int = Field(..., ge=1, le=2)
    EDUCATION: int = Field(..., ge=1, le=4)
    MARRIAGE: int = Field(..., ge=1, le=3)
    AGE: int = Field(..., ge=18, le=120)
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


class TokenRequest(BaseModel):
    username: str
    password: str


# ─── Inference logic ───

def _evaluate_single(name: str, model, X: np.ndarray) -> dict:
    """Run predict_proba on a single model (thread-safe)."""
    try:
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X)
            fraud_prob = float(probs[0][1]) if probs.shape[1] > 1 else float(probs[0][0])
        else:
            fraud_prob = float(model.predict(X)[0])
        return {"model_name": name.replace("_best", ""), "probability": round(fraud_prob, 4), "status": "real"}
    except Exception as exc:
        logger.error("Inference error [%s]: %s", name, exc)
        return {"model_name": name.replace("_best", ""), "probability": 0.0, "status": "error"}


def _mock_probability(name: str, feature_sum: float) -> dict:
    """Deterministic pseudo-probability for models that couldn't be loaded."""
    clean = name.replace("_best", "")
    offset = len(clean) * 0.05
    prob = 0.1 + (math.sin(feature_sum + offset) + 1) * 0.425
    return {"model_name": clean, "probability": round(prob, 4), "status": "mocked"}


# ─── Explainable AI: Model-Based Feature Ablation ───

FEATURE_NAMES = [
    "LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE",
    "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "BILL_AMT1", "BILL_AMT2", "BILL_AMT3", "BILL_AMT4", "BILL_AMT5", "BILL_AMT6",
    "PAY_AMT1", "PAY_AMT2", "PAY_AMT3", "PAY_AMT4", "PAY_AMT5", "PAY_AMT6",
]

# Baseline "safe" profile. Perturbing user input to this baseline
# reveals how much risk the user's specific feature value is contributing.
SAFE_BASELINE = np.array([
    200000, 2, 2, 1, 35, 
    -1, -1, -1, -1, -1, -1, 
    0, 0, 0, 0, 0, 0, 
    10000, 10000, 10000, 10000, 10000, 10000
], dtype=np.float32)


def _evaluate_single(name: str, model, X_batch: np.ndarray) -> dict:
    """
    Run predict_proba on a batch. 
    X_batch[0] is the original input. X_batch[1:24] are feature-ablated inputs.
    """
    clean = name.replace("_best", "")
    try:
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X_batch)
            fraud_probs = probs[:, 1] if probs.shape[1] > 1 else probs[:, 0]
        else:
            fraud_probs = model.predict(X_batch)
        
        base_prob = float(fraud_probs[0])
        contributions = (base_prob - fraud_probs[1:]).tolist()

        return {
            "model_name": clean, 
            "probability": round(base_prob, 4), 
            "contributions": contributions,
            "status": "real"
        }
    except Exception as exc:
        logger.error("Inference error [%s]: %s", name, exc)
        return {
            "model_name": clean, 
            "probability": 0.0, 
            "contributions": [0.0] * 23,
            "status": "error"
        }


def _mock_probability(name: str, X_batch: np.ndarray) -> dict:
    """Deterministic pseudo-probability evaluated on the batch."""
    clean = name.replace("_best", "")
    offset = len(clean) * 0.05
    probs = []
    for i in range(X_batch.shape[0]):
        feat_sum = float(np.sum(np.abs(X_batch[i])))
        prob = 0.1 + (math.sin(feat_sum + offset) + 1) * 0.425
        probs.append(prob)
    
    base_prob = probs[0]
    contributions = [base_prob - p for p in probs[1:]]
    return {
        "model_name": clean, 
        "probability": round(base_prob, 4), 
        "contributions": contributions,
        "status": "mocked"
    }


# ─── Routes ───

@app.get("/health")
async def health():
    return {"status": "ok", "models_loaded": len(_models), "models_mocked": len(_mocked)}


@app.post("/auth/token")
async def get_token(body: TokenRequest):
    if JWT_SECRET == "dev-secret-change-in-prod":
        return {"token": create_jwt({"sub": body.username}), "expires_in": JWT_EXPIRY_SECONDS}
    if body.username == "admin" and body.password == os.getenv("ADMIN_PASSWORD", "admin"):
        return {"token": create_jwt({"sub": body.username, "role": "admin"}), "expires_in": JWT_EXPIRY_SECONDS}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


@app.post("/predict")
async def predict(data: CreditFeatures, _user: dict = Depends(require_auth)):
    features = [
        data.LIMIT_BAL, data.SEX, data.EDUCATION, data.MARRIAGE, data.AGE,
        data.PAY_0, data.PAY_2, data.PAY_3, data.PAY_4, data.PAY_5, data.PAY_6,
        data.BILL_AMT1, data.BILL_AMT2, data.BILL_AMT3, data.BILL_AMT4, data.BILL_AMT5, data.BILL_AMT6,
        data.PAY_AMT1, data.PAY_AMT2, data.PAY_AMT3, data.PAY_AMT4, data.PAY_AMT5, data.PAY_AMT6,
    ]
    
    # Create batch: index 0 is unmodified, 1-23 iterate over each feature replaced with SAFE_BASELINE
    original_X = np.array(features, dtype=np.float32)
    batch = [original_X]
    for i in range(23):
        perturbed = original_X.copy()
        perturbed[i] = SAFE_BASELINE[i]
        batch.append(perturbed)
        
    X_batch = np.array(batch, dtype=np.float32)

    # Execute all models on the full batch
    coros = [asyncio.to_thread(_evaluate_single, n, m, X_batch) for n, m in _models.items()]
    real_results = list(await asyncio.gather(*coros)) if coros else []
    
    mocked_results = [_mock_probability(n, X_batch) for n in _mocked]
    results = real_results + mocked_results

    # Aggregate feature contributions across all evaluating models
    total_contributions = np.zeros(23)
    valid_count = 0
    max_model_per_feat = [""] * 23
    max_score_per_feat = np.zeros(23)

    for r in results:
        if r["status"] in ["real", "mocked"]:
            conts = np.array(r["contributions"])
            total_contributions += conts
            valid_count += 1
            
            for i in range(23):
                if conts[i] > max_score_per_feat[i]:
                    max_score_per_feat[i] = conts[i]
                    max_model_per_feat[i] = r["model_name"]
                    
            # Remove bulky contribution payload from client response
            del r["contributions"]
            
    if valid_count > 0:
        total_contributions /= valid_count

    # Construct Extract AI flags
    risk_flags = []
    for i, score in enumerate(total_contributions):
        # If score > 0, changing to a SAFE baseline dropped the risk probability.
        # This implies this specific user feature is increasing risk.
        if score > 0.015:  # 1.5% probability contribution threshold
            severity = "high" if score > 0.08 else "medium" if score > 0.04 else "low"
            risk_flags.append({
                "param": FEATURE_NAMES[i],
                "score": float(score),
                "severity": severity,
                "value": features[i],
                "max_model": max_model_per_feat[i],
                "max_model_score": float(max_score_per_feat[i]),
                "reason": f"Systemic risk increase. Highest detector: {max_model_per_feat[i]} (+{max_score_per_feat[i]*100:.1f}%)"
            })
            
    # Sort highest risk contribution first
    risk_flags.sort(key=lambda x: x["score"], reverse=True)

    return {
        "results": results,
        "risk_flags": risk_flags,
        "risk_summary": {
            "high": sum(1 for f in risk_flags if f["severity"] == "high"),
            "medium": sum(1 for f in risk_flags if f["severity"] == "medium"),
            "low": sum(1 for f in risk_flags if f["severity"] == "low"),
        },
    }
