import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import os

# --- CONFIGURATION ---
SPI_ENGINE_URL = os.getenv("SPI_ENGINE_URL", "http://localhost:8000")
BI_ENGINE_URL = os.getenv("BI_ENGINE_URL", "http://localhost:8001")
REFERRAL_SCORER_URL = os.getenv("REFERRAL_SCORER_URL", "http://localhost:8002")

st.set_page_config(page_title="IntelliScore AI", page_icon="🎯", layout="wide")

# --- CSS STYLING ---
st.markdown("""
<style>
    .main-header { font-size: 3rem; font-weight: bold; color: #1f77b4; text-align: center; margin-bottom: 2rem; }
    .stButton>button { width: 100%; }
</style>
""", unsafe_allow_html=True)

# --- API FUNCTIONS ---
def score_referral(data):
    """Call the Backend Scorer API"""
    try:
        url = f"{REFERRAL_SCORER_URL}/api/v1/score"
        response = requests.post(url, json=data, timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Error {response.status_code}: {response.text}"}
    except Exception as e:
        return {"error": f"Connection Failed: {str(e)}"}

def check_health(url, name):
    try:
        target = f"{url}/health"
        if "8000" in url: target = f"{url}/" 
        r = requests.get(target, timeout=1)
        return r.status_code == 200
    except:
        return False

def process_kyc_document(uploaded_file):
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        try:
            return requests.post(f"{SPI_ENGINE_URL}/process-document", files=files, timeout=30).json()
        except:
            return requests.post(f"{SPI_ENGINE_URL}/extract", files=files, timeout=30).json()
    except Exception as e:
        return {"status": "error", "message": str(e)}

def get_summary_stats():
    try:
        return requests.get(f"{BI_ENGINE_URL}/api/v1/summary", timeout=5).json()
    except:
        return None

# --- UI MODULES ---
def show_kyc_module():
    st.header("🆔 KYC Processing")
    uploaded_file = st.file_uploader("Choose an image", type=['jpg', 'jpeg', 'png'])
    if uploaded_file:
        st.image(uploaded_file, caption="Preview", width=300)
        if st.button("⚡ Extract Data", type="primary"):
            with st.spinner("Analyzing..."):
                result = process_kyc_document(uploaded_file)
            st.json(result)

def show_referral_scorer():
    st.header("🎯 Referral Success Predictor (Connected to AI)")
    
    c1, c2, c3 = st.columns(3)
    with c1: income = st.number_input("Income ($)", 50000)
    with c2: loan = st.number_input("Loan Amount ($)", 10000)
    with c3: credit = st.slider("Credit Score", 300, 850, 700)
    
    if st.button("🔮 Predict Success", type="primary"):
        with st.spinner("Asking trained XGBoost model..."):
            # Payload with ALL required fields
            payload = {
                "income": income,
                "loan_amount": loan,
                "client_credit_score": credit,
                "partner_tier": "Gold",
                "partner_region": "North",
                "product_category": "Loans",
                "client_income_level": "Medium",
                "deal_value": loan,
                "response_time_hours": 24,
                "documentation_completeness": 1.0,
                "commission_rate": 0.1
            }
            
            result = score_referral(payload)
            
            if "error" in result:
                st.error(f"❌ {result['error']}")
            else:
                score = result.get("score", 0)
                risk = result.get("risk_level", "Unknown")
                prob = result.get("probability", "0%")
                version = result.get("model_version", "v1")

                st.success("✅ Prediction Complete")
                m1, m2, m3 = st.columns(3)
                m1.metric("AI Score", score)
                m2.metric("Probability", prob)
                m3.metric("Risk Level", risk)
                st.caption(f"🧠 Model Source: {version}")

def show_dashboard():
    st.header("📊 Executive Dashboard")
    stats = get_summary_stats()
    if stats:
        c1, c2 = st.columns(2)
        c1.metric("Referrals", stats.get('total_referrals', 0))
        c2.metric("Revenue", f"${stats.get('total_revenue', 0):,.0f}")
    else:
        st.warning("Waiting for BI Engine...")

# --- MAIN ---
def main():
    st.markdown('<h1 class="main-header">🎯 IntelliScore AI</h1>', unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### 🏢 Enterprise Portal")
        st.markdown("---")
        c1, c2 = st.columns(2)
        c1.metric("Scorer", "🟢" if check_health(REFERRAL_SCORER_URL, "Scorer") else "🔴")
        c2.metric("KYC", "🟢" if check_health(SPI_ENGINE_URL, "KYC") else "🔴")
        st.markdown("---")
        page = st.radio("Navigate", ["Referral Scorer", "KYC Processing", "Dashboard"])

    if page == "Referral Scorer":
        show_referral_scorer()
    elif page == "KYC Processing":
        show_kyc_module()
    elif page == "Dashboard":
        show_dashboard()

if __name__ == "__main__":
    main()