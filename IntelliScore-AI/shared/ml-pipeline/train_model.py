# ===================================================================
# ML PIPELINE - REFERRAL SCORING SYSTEM
# File: shared/ml-pipeline/train_model.py
# ===================================================================

"""
Complete ML Pipeline for Referral Success Prediction
Includes: Data Preparation, Feature Engineering, Model Training, Evaluation
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, 
    f1_score, roc_auc_score, classification_report
)
import joblib
import json
from datetime import datetime
import os
import mlflow
import mlflow.sklearn

# ===================================================================
# FEATURE ENGINEERING
# ===================================================================

class FeatureEngineer:
    """Feature engineering for referral scoring"""
    
    def __init__(self):
        self.feature_names = []
    
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create engineered features"""
        df_eng = df.copy()
        
        # 1. Create target variable
        df_eng['success'] = (df_eng['status'] == 'Won').astype(int)
        
        # 2. Partner tier encoding
        tier_map = {'Bronze': 1, 'Silver': 2, 'Gold': 3, 'Platinum': 4}
        df_eng['tier_encoded'] = df_eng['partner_tier'].map(tier_map)
        
        # 3. Region encoding
        region_map = {'North': 1, 'South': 2, 'East': 3, 'West': 4, 'Central': 5}
        df_eng['region_encoded'] = df_eng['partner_region'].map(region_map)
        
        # 4. Product category encoding
        cat_map = {'Deposits': 1, 'Cards': 2, 'Loans': 3, 'Investments': 4, 'Insurance': 5}
        df_eng['category_encoded'] = df_eng['product_category'].map(cat_map)
        
        # 5. Income level encoding
        income_map = {'Low': 1, 'Medium': 2, 'High': 3, 'Very High': 4}
        df_eng['income_encoded'] = df_eng['client_income_level'].map(income_map)
        
        # 6. Binary features
        df_eng['fast_response'] = (df_eng['response_time_hours'] < 24).astype(int)
        df_eng['high_credit'] = (df_eng['client_credit_score'] >= 700).astype(int)
        df_eng['docs_complete'] = (df_eng['documentation_completeness'] >= 0.8).astype(int)
        df_eng['high_value'] = (df_eng['deal_value'] >= df_eng['deal_value'].quantile(0.75)).astype(int)
        
        # 7. Interaction features
        df_eng['tier_response'] = df_eng['tier_encoded'] / (df_eng['response_time_hours'] + 1)
        df_eng['credit_docs'] = df_eng['client_credit_score'] * df_eng['documentation_completeness']
        
        # 8. Log transformations
        df_eng['log_deal_value'] = np.log1p(df_eng['deal_value'])
        df_eng['log_response_time'] = np.log1p(df_eng['response_time_hours'])
        
        return df_eng
    
    def get_feature_columns(self) -> list:
        """Get list of feature columns for model"""
        return [
            'tier_encoded', 'region_encoded', 'category_encoded', 'income_encoded',
            'deal_value', 'client_credit_score', 'response_time_hours',
            'documentation_completeness', 'commission_rate',
            'fast_response', 'high_credit', 'docs_complete', 'high_value',
            'tier_response', 'credit_docs', 'log_deal_value', 'log_response_time'
        ]

# ===================================================================
# MODEL TRAINER
# ===================================================================

class ModelTrainer:
    """Train and evaluate referral scoring models"""
    
    def __init__(self, mlflow_tracking_uri="http://localhost:5000"):
        self.feature_engineer = FeatureEngineer()
        self.models = {}
        self.results = {}
        mlflow.set_tracking_uri(mlflow_tracking_uri)
        mlflow.set_experiment("referral-scoring")
    
    def prepare_data(self, data_path: str):
        """Load and prepare data"""
        print("📊 Loading data...")
        df = pd.read_csv(data_path)
        
        # Engineer features
        print("🔧 Engineering features...")
        df_eng = self.feature_engineer.create_features(df)
        
        # Get features and target
        feature_cols = self.feature_engineer.get_feature_columns()
        X = df_eng[feature_cols]
        y = df_eng['success']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"✅ Data prepared:")
        print(f"   Training: {X_train.shape}")
        print(f"   Testing: {X_test.shape}")
        print(f"   Features: {len(feature_cols)}")
        print(f"   Positive rate: {y_train.mean():.3f}")
        
        return X_train, X_test, y_train, y_test, feature_cols
    
    def train_random_forest(self, X_train, y_train, X_test, y_test):
        """Train Random Forest model"""
        print("\n🌲 Training Random Forest...")
        
        with mlflow.start_run(run_name="random_forest"):
            model = RandomForestClassifier(
                n_estimators=200,
                max_depth=15,
                min_samples_split=10,
                random_state=42,
                n_jobs=-1
            )
            
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            y_pred_proba = model.predict_proba(X_test)[:, 1]
            
            metrics = {
                'accuracy': accuracy_score(y_test, y_pred),
                'precision': precision_score(y_test, y_pred),
                'recall': recall_score(y_test, y_pred),
                'f1_score': f1_score(y_test, y_pred),
                'roc_auc': roc_auc_score(y_test, y_pred_proba)
            }
            
            # Log to MLflow
            mlflow.log_params({
                "model_type": "RandomForest",
                "n_estimators": 200,
                "max_depth": 15
            })
            mlflow.log_metrics(metrics)
            mlflow.sklearn.log_model(model, "model")
            
            self.models['random_forest'] = model
            self.results['random_forest'] = metrics
            
            print(f"✅ Random Forest - ROC AUC: {metrics['roc_auc']:.4f}")
            return model, metrics
    
    def train_xgboost(self, X_train, y_train, X_test, y_test):
        """Train XGBoost model"""
        print("\n🚀 Training XGBoost...")
        
        with mlflow.start_run(run_name="xgboost"):
            model = XGBClassifier(
                n_estimators=200,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                use_label_encoder=False,
                eval_metric='logloss'
            )
            
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            y_pred_proba = model.predict_proba(X_test)[:, 1]
            
            metrics = {
                'accuracy': accuracy_score(y_test, y_pred),
                'precision': precision_score(y_test, y_pred),
                'recall': recall_score(y_test, y_pred),
                'f1_score': f1_score(y_test, y_pred),
                'roc_auc': roc_auc_score(y_test, y_pred_proba)
            }
            
            # Log to MLflow
            mlflow.log_params({
                "model_type": "XGBoost",
                "n_estimators": 200,
                "max_depth": 6,
                "learning_rate": 0.1
            })
            mlflow.log_metrics(metrics)
            mlflow.sklearn.log_model(model, "model")
            
            self.models['xgboost'] = model
            self.results['xgboost'] = metrics
            
            print(f"✅ XGBoost - ROC AUC: {metrics['roc_auc']:.4f}")
            return model, metrics
    
    def compare_models(self):
        """Compare all models and select best"""
        print("\n📊 MODEL COMPARISON")
        print("="*60)
        
        results_df = pd.DataFrame(self.results).T
        print(results_df.round(4))
        
        best_model_name = results_df['roc_auc'].idxmax()
        best_model = self.models[best_model_name]
        
        print(f"\n🏆 Best Model: {best_model_name}")
        print(f"   ROC AUC: {results_df.loc[best_model_name, 'roc_auc']:.4f}")
        
        return best_model_name, best_model
    
    def save_model(self, model, model_name: str, feature_cols: list, 
                   output_dir='data/models/referral'):
        """Save model and metadata"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save model
        model_path = os.path.join(output_dir, 'best_model.pkl')
        joblib.dump(model, model_path)
        
        # Save feature columns
        feature_path = os.path.join(output_dir, 'feature_columns.pkl')
        joblib.dump(feature_cols, feature_path)
        
        # Save metadata
        metadata = {
            'model_type': model_name,
            'trained_at': datetime.now().isoformat(),
            'n_features': len(feature_cols),
            'feature_columns': feature_cols,
            'metrics': {k: float(v) for k, v in self.results[model_name].items()}
        }
        
        metadata_path = os.path.join(output_dir, 'metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"\n✅ Model saved to {output_dir}/")
        print(f"   - best_model.pkl")
        print(f"   - feature_columns.pkl")
        print(f"   - metadata.json")

# ===================================================================
# MAIN TRAINING PIPELINE
# ===================================================================

def main():
    """Execute complete training pipeline"""
    print("="*60)
    print("INTELLISCORE AI - MODEL TRAINING PIPELINE")
    print("="*60)
    
    # Initialize trainer
    trainer = ModelTrainer()
    
    # Prepare data
    X_train, X_test, y_train, y_test, feature_cols = trainer.prepare_data(
        'data/raw/bi/referrals.csv'
    )
    
    # Train models
    trainer.train_random_forest(X_train, y_train, X_test, y_test)
    trainer.train_xgboost(X_train, y_train, X_test, y_test)
    
    # Compare and select best
    best_name, best_model = trainer.compare_models()
    
    # Save best model
    trainer.save_model(best_model, best_name, feature_cols)
    
    print("\n" + "="*60)
    print("✅ TRAINING COMPLETE!")
    print("="*60)
    print(f"Best model: {best_name}")
    print("View results: http://localhost:5000")
    print("="*60)

if __name__ == "__main__":
    main()

