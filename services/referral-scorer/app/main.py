
# ===================================================================
# REFERRAL SCORING SERVICE
# File: services/referral-scorer/app/main.py
# ===================================================================

"""
Referral Scoring Service - Production API
Real-time referral success prediction
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List
import pandas as pd
import numpy as np
import joblib
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="IntelliScore Referral Scorer",
    description="ML-powered referral success prediction",
    version="1.0.0"
)

# Global model and features
model = None
feature_columns = None
feature_engineer = None

class ReferralInput(BaseModel):
    partner_tier: str = Field(..., description="Bronze/Silver/Gold/Platinum")
    partner_region: str
    product_category: str
    client_income_level: str
    deal_value: float = Field(..., gt=0)
    client_credit_score: float = Field(..., ge=300, le=850)
    response_time_hours: float = Field(..., ge=0)
    documentation_completeness: float = Field(..., ge=0, le=1)
    commission_rate: float = Field(..., ge=0, le=1)

class PredictionResult(BaseModel):
    success_probability: float
    risk_level: str
    priority: str
    recommendation: str
    key_factors: Dict[str, float]

@app.on_event("startup")
async def load_model():
    """Load model on startup"""
    global model, feature_columns, feature_engineer
    
    try:
        model = joblib.load('data/models/referral/best_model.pkl')
        feature_columns = joblib.load('data/models/referral/feature_columns.pkl')
        
        # Import feature engineer
        import sys
        sys.path.append('shared/ml-pipeline')
        from train_model import FeatureEngineer
        feature_engineer = FeatureEngineer()
        
        logger.info("✅ Model loaded successfully")
    except Exception as e:
        logger.error(f"❌ Error loading model: {str(e)}")
        raise

@app.post("/api/v1/score", response_model=PredictionResult)
async def score_referral(referral: ReferralInput):
    """Score a single referral"""
    try:
        # Convert to DataFrame
        input_dict = referral.dict()
        input_dict['status'] = 'Submitted'  # Dummy for feature engineering
        df = pd.DataFrame([input_dict])
        
        # Engineer features
        df_eng = feature_engineer.create_features(df)
        X = df_eng[feature_columns]
        
        # Predict
        probability = model.predict_proba(X)[0][1]
        
        # Determine risk and priority
        if probability >= 0.7:
            risk = "Low Risk"
            priority = "HIGH"
            recommendation = "✅ Fast-track approval - High success probability"
        elif probability >= 0.5:
            risk = "Medium Risk"
            priority = "MEDIUM"
            recommendation = "⚠️ Standard processing - Moderate success chance"
        else:
            risk = "High Risk"
            priority = "LOW"
            recommendation = "🔍 Additional validation recommended"
        
        # Key factors
        factors = {
            'partner_tier': 0.9 if referral.partner_tier == 'Platinum' else 0.5,
            'response_speed': 1.0 if referral.response_time_hours < 24 else 0.5,
            'documentation': referral.documentation_completeness,
            'credit_score': (referral.client_credit_score - 300) / 550
        }
        
        return PredictionResult(
            success_probability=round(probability, 4),
            risk_level=risk,
            priority=priority,
            recommendation=recommendation,
            key_factors=factors
        )
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "healthy", "model_loaded": model is not None}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)