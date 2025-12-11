import sys
import os
import pandas as pd
import mlflow
import mlflow.sklearn
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

# --- 1. SETUP PATHS ---
# Add the shared folder to path so we can import FeatureEngineer
sys.path.append("/app/shared/ml-pipeline")

# Attempt import
try:
    from train_model import FeatureEngineer
except ImportError as e:
    print(f"⚠️ Warning: Could not import FeatureEngineer. Error: {e}")

# --- 2. CONFIGURATION ---
app = FastAPI(title="Referral Scorer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Force local file storage
mlflow.set_tracking_uri("file:///app/mlruns")

# --- 3. DATA SCHEMA ---
class ReferralRequest(BaseModel):
    income: float
    loan_amount: float
    client_credit_score: float
    partner_tier: str
    # Default values prevent 422 Errors if frontend forgets them
    partner_region: str = "North"
    product_category: str = "Loans"
    client_income_level: str = "Medium"
    deal_value: float = 0.0
    response_time_hours: float = 24.0
    documentation_completeness: float = 1.0
    commission_rate: float = 0.0

@app.get("/health")
def health():
    return {"status": "active", "service": "Referral Scorer"}

@app.post("/api/v1/score")
def score(request: ReferralRequest):
    try:
        # A. Load Model
        experiment = mlflow.get_experiment_by_name("Referral_Scorer_v1")
        if not experiment:
            return {"error": "Model not trained yet. Run training script."}
        
        runs = mlflow.search_runs(
            experiment_ids=[experiment.experiment_id], 
            order_by=["start_time DESC"], 
            max_results=1
        )
        
        if runs.empty:
            return {"error": "No runs found."}
            
        run_id = runs.iloc[0].run_id
        model_uri = f"runs:/{run_id}/model"
        model = mlflow.sklearn.load_model(model_uri)

        # B. Prepare Data
        data_dict = request.dict()
        df_raw = pd.DataFrame([data_dict])
        
        # C. Feature Engineering
        engineer = FeatureEngineer()
        df_eng = engineer.create_features(df_raw)
        feature_cols = engineer.get_feature_columns()
        
        # Ensure columns exist
        for col in feature_cols:
            if col not in df_eng.columns: df_eng[col] = 0
            
        X_input = df_eng[feature_cols]

        # D. Predict
        probability = model.predict_proba(X_input)[0][1]

        return {
            "score": int(probability * 1000),
            "probability": f"{probability:.2%}",
            "risk_level": "Low" if probability > 0.7 else "High",
            "model_version": run_id
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)