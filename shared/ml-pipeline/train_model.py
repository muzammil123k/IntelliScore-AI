# ===================================================================
# ML PIPELINE - REFERRAL SCORING SYSTEM
# ===================================================================

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
import joblib
import os
import mlflow
import mlflow.sklearn

# --- 1. FEATURE ENGINEERING ---
class FeatureEngineer:
    def __init__(self):
        pass
    
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df_eng = df.copy()
        
        # Create Target
        if 'status' in df_eng.columns:
            df_eng['success'] = (df_eng['status'] == 'Won').astype(int)
        else:
            df_eng['success'] = 0
        
        # Simple Mappings
        tier_map = {'Bronze': 1, 'Silver': 2, 'Gold': 3, 'Platinum': 4}
        df_eng['tier_encoded'] = df_eng['partner_tier'].map(tier_map).fillna(1)
        
        region_map = {'North': 1, 'South': 2, 'East': 3, 'West': 4, 'Central': 5}
        df_eng['region_encoded'] = df_eng['partner_region'].map(region_map).fillna(1)
        
        # Numeric cleanups
        df_eng['deal_value'] = pd.to_numeric(df_eng['deal_value'], errors='coerce').fillna(10000)
        df_eng['client_credit_score'] = pd.to_numeric(df_eng['client_credit_score'], errors='coerce').fillna(700)
        df_eng['response_time_hours'] = pd.to_numeric(df_eng['response_time_hours'], errors='coerce').fillna(24)
        
        # Features
        df_eng['high_value'] = (df_eng['deal_value'] > 15000).astype(int)
        df_eng['log_deal_value'] = np.log1p(df_eng['deal_value'])
        
        return df_eng
    
    def get_feature_columns(self):
        return [
            'tier_encoded', 'region_encoded', 
            'deal_value', 'client_credit_score', 'response_time_hours',
            'high_value', 'log_deal_value'
        ]

# --- 2. MODEL TRAINER ---
class ModelTrainer:
    def __init__(self):
        # *** THE FIX IS HERE: Force local file storage ***
        self.tracking_uri = "file:///app/mlruns"
        mlflow.set_tracking_uri(self.tracking_uri)
        mlflow.set_experiment("Referral_Scorer_v1")
        self.feature_engineer = FeatureEngineer()

    def prepare_data(self, data_path):
        print("📊 Loading Data...")
        if os.path.exists(data_path):
            df = pd.read_csv(data_path)
        else:
            print("⚠️ CSV not found. Generating dummy data...")
            df = pd.DataFrame({
                'status': np.random.choice(['Won', 'Lost'], 200),
                'partner_tier': np.random.choice(['Bronze', 'Silver', 'Gold'], 200),
                'partner_region': np.random.choice(['North', 'South'], 200),
                'product_category': np.random.choice(['Loans', 'Cards'], 200),
                'deal_value': np.random.randint(5000, 50000, 200),
                'client_credit_score': np.random.randint(600, 850, 200),
                'response_time_hours': np.random.randint(1, 48, 200)
            })
            
        df_eng = self.feature_engineer.create_features(df)
        cols = self.feature_engineer.get_feature_columns()
        
        X = df_eng[cols]
        y = df_eng['success']
        return train_test_split(X, y, test_size=0.2, random_state=42)

    def train(self):
        X_train, X_test, y_train, y_test = self.prepare_data('/app/data/raw/bi/referrals.csv')
        
        print(f"🚀 Training XGBoost Model (Tracking URI: {self.tracking_uri})...")
        
        with mlflow.start_run(run_name="xgboost_v1"):
            model = XGBClassifier(use_label_encoder=False, eval_metric='logloss')
            model.fit(X_train, y_train)
            
            # Evaluate
            preds = model.predict(X_test)
            acc = accuracy_score(y_test, preds)
            
            # Log to MLflow
            mlflow.log_metric("accuracy", acc)
            mlflow.sklearn.log_model(model, "model")
            
            print(f"✅ Model Trained! Accuracy: {acc:.2f}")
            print(f"💾 Saved to: {mlflow.get_tracking_uri()}")

if __name__ == "__main__":
    trainer = ModelTrainer()
    trainer.train()