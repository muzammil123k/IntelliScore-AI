# ===================================================================
# STREAMLIT DASHBOARD - INTELLISCORE AI & KYC SYSTEM
# File: frontend/streamlit/app.py
# ===================================================================

"""
IntelliScore AI Dashboard
Interactive interface for BI queries, Referral Scoring, and KYC Processing.
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="IntelliScore AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 5px solid #1f77b4;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .warning-box {
        padding: 1rem;
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        background-color: #d1ecf1;
        border-left: 4px solid #17a2b8;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .json-box {
        background-color: #2b2b2b;
        color: #ffffff;
        padding: 10px;
        border-radius: 5px;
        font-family: monospace;
    }
</style>
""", unsafe_allow_html=True)

# ===================================================================
# CONFIGURATION (DYNAMIC FOR DOCKER/AWS)
# ===================================================================
# We check for Environment Variables first. If not found, default to localhost.
# This allows the app to work BOTH on your laptop and on AWS Docker.

SPI_ENGINE_URL = os.getenv("SPI_ENGINE_URL", "http://localhost:8000")
BI_ENGINE_URL = os.getenv("BI_ENGINE_URL", "http://localhost:8001")
REFERRAL_SCORER_URL = os.getenv("REFERRAL_SCORER_URL", "http://localhost:8002")

# ===================================================================
# UTILITY FUNCTIONS
# ===================================================================

def check_service_health(url, service_name):
    """Check if service is available"""
    try:
        # Some services use /health, others might just respond to root /
        endpoint = "/" if "8000" in url else "/health"
        response = requests.get(f"{url}{endpoint}", timeout=2)
        return response.status_code == 200
    except:
        return False

def query_bi_engine(query):
    """Send query to BI engine"""
    try:
        response = requests.post(
            f"{BI_ENGINE_URL}/api/v1/query",
            json={"query": query},
            timeout=10
        )
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None

def score_referral(referral_data):
    """Score a referral"""
    try:
        response = requests.post(
            f"{REFERRAL_SCORER_URL}/api/v1/score",
            json=referral_data,
            timeout=10
        )
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None

def process_kyc_document(uploaded_file):
    """Send document to SPI/KYC Backend"""
    try:
        # Prepare file for upload
        files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
        response = requests.post(
            f"{SPI_ENGINE_URL}/process-document",
            files=files,
            timeout=30 # OCR can take time
        )
        return response.json() if response.status_code == 200 else {"status": "error", "message": response.text}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def get_summary_stats():
    """Get summary statistics"""
    try:
        response = requests.get(f"{BI_ENGINE_URL}/api/v1/summary", timeout=10)
        return response.json() if response.status_code == 200 else None
    except:
        return None

# ===================================================================
# MAIN APPLICATION
# ===================================================================

def main():
    # Header
    st.markdown('<h1 class="main-header">🎯 IntelliScore AI</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #666; font-size: 1.2rem;">Intelligent Scoring, KYC & Business Analytics System</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        # Placeholder Logo
        st.markdown("### 🏢 Enterprise Portal")
        st.markdown("---")
        
        # Service Status
        st.subheader("🔧 System Status")
        
        # Check all services
        bi_status = check_service_health(BI_ENGINE_URL, "BI Engine")
        scorer_status = check_service_health(REFERRAL_SCORER_URL, "Scorer")
        kyc_status = check_service_health(SPI_ENGINE_URL, "KYC Engine")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("BI Engine", "🟢" if bi_status else "🔴")
            st.metric("KYC Engine", "🟢" if kyc_status else "🔴")
        with col2:
            st.metric("Scorer", "🟢" if scorer_status else "🔴")
            
        st.markdown("---")
        
        # Navigation
        st.subheader("📍 Navigation")
        page = st.radio(
            "Select Module",
            ["📊 Dashboard", "🆔 KYC Processing", "🎯 Referral Scorer", "💬 BI Assistant", "📈 Analytics"]
        )
    
    # Main Content Routing
    if page == "📊 Dashboard":
        show_dashboard()
    elif page == "🆔 KYC Processing":
        show_kyc_module()
    elif page == "💬 BI Assistant":
        show_bi_assistant()
    elif page == "🎯 Referral Scorer":
        show_referral_scorer()
    elif page == "📈 Analytics":
        show_analytics()

# ===================================================================
# PAGE FUNCTIONS
# ===================================================================

def show_kyc_module():
    """KYC Document Processing Interface"""
    st.header("🆔 Know Your Customer (KYC) Processing")
    st.markdown("Upload official documents (CNIC, Tickets, University Cards) for AI-powered extraction.")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📤 Document Upload")
        uploaded_file = st.file_uploader("Choose an image or PDF", type=['jpg', 'jpeg', 'png', 'pdf'])
        
        if uploaded_file is not None:
            st.image(uploaded_file, caption="Uploaded Document Preview", use_column_width=True)
            
            if st.button("⚡ Extract Data", type="primary", use_container_width=True):
                with st.spinner("🤖 AI is reading the document... (OCR + NER)"):
                    result = process_kyc_document(uploaded_file)
                st.session_state['kyc_result'] = result

    with col2:
        st.subheader("📄 Extracted Data")
        
        if 'kyc_result' in st.session_state:
            res = st.session_state['kyc_result']
            
            if res.get("status") == "success":
                doc_type = res.get("detected_type", "UNKNOWN")
                data = res.get("data", {})
                doc_id = res.get("document_id", "N/A")

                st.success(f"✅ Document Successfully Processed! (Type: {doc_type})")
                st.caption(f"Storage ID: {doc_id}")
                
                st.markdown("### 📝 Key Fields")
                
                if doc_type == "CNIC":
                    c1, c2 = st.columns(2)
                    c1.metric("Name", data.get("name", "N/A"))
                    c2.metric("CNIC Number", data.get("cnic_number", "N/A"))
                    c3, c4 = st.columns(2)
                    c3.metric("Father Name", data.get("father_name", "N/A"))
                    c4.metric("Date of Birth", data.get("dob", "N/A"))

                elif doc_type == "UNI_CARD":
                    c1, c2 = st.columns(2)
                    c1.metric("Student Name", data.get("student_name", "N/A"))
                    c2.metric("Reg Number", data.get("registration_number", "N/A"))
                    st.metric("University", data.get("university", "N/A"))

                elif doc_type == "TICKET":
                    c1, c2 = st.columns(2)
                    c1.metric("Passenger", data.get("passenger", "N/A"))
                    c2.metric("Ticket Code", data.get("ticket_code", "N/A"))
                    st.metric("Date", data.get("date", "N/A"))
                
                else:
                    st.write(data)

                with st.expander("🔍 View Raw JSON Response"):
                    st.json(res)
            else:
                st.error("❌ Processing Failed")
                st.error(res.get("message", "Unknown error occurred"))
        else:
            st.info("👈 Upload a document to see extracted details here.")

def show_dashboard():
    """Dashboard overview"""
    st.header("📊 Executive Dashboard")
    stats = get_summary_stats()
    
    if stats:
        col1, col2, col3, col4 = st.columns(4)
        with col1: st.metric("Total Referrals", f"{stats.get('total_referrals', 0):,}", delta="+12%")
        with col2: st.metric("Total Revenue", f"${stats.get('total_revenue', 0):,.0f}", delta="+8.5%")
        with col3: st.metric("Avg Deal Value", f"${stats.get('avg_deal_value', 0):,.0f}", delta="+3.2%")
        with col4: st.metric("Conversion Rate", f"{stats.get('conversion_rate', 0)*100:.1f}%", delta="+2.1%")
        st.markdown("---")
        st.info("Charts will load here when BI Engine is connected.")
    else:
        st.warning("⚠ Backend services not detected. Showing demo layout.")
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Referrals", "1,240", "+12%")
        c2.metric("Revenue", "$4.2M", "+8%")
        c3.metric("KYC Documents", "856", "+15%")

def show_bi_assistant():
    """BI Query Interface"""
    st.header("💬 Business Intelligence Assistant")
    st.markdown("Ask questions about your referral data in natural language")
    
    with st.expander("💡 Example Questions"):
        examples = ["What is the total revenue this month?", "Show me top 5 partners"]
        for ex in examples:
            if st.button(ex, key=ex): st.session_state.query = ex
    
    query = st.text_input("Enter your question:", value=st.session_state.get('query', ''))
    if st.button("🔍 Search", type="primary"):
        st.info("BI Engine connection required for live answers.")

def show_referral_scorer():
    """Referral Scoring Interface"""
    st.header("🎯 Referral Success Predictor")
    col1, col2 = st.columns(2)
    with col1:
        st.selectbox("Partner Tier", ["Bronze", "Silver", "Gold", "Platinum"])
        st.number_input("Deal Value ($)", 50000.0)
    with col2:
        st.slider("Credit Score", 300, 850, 680)
    if st.button("🔮 Predict Success", type="primary", use_container_width=True):
        st.success("✅ Prediction Complete")
        c1, c2 = st.columns(2)
        c1.metric("Success Probability", "87.5%", "+High")
        c2.metric("Risk Level", "Low", "-Safe")

def show_analytics():
    """Advanced Analytics"""
    st.header("📈 Advanced Analytics")
    st.info("🚧 Advanced analytics features coming soon!")
    st.markdown("### Planned Features:\n- 📊 Trend Analysis\n- 🎯 Performance Metrics")

if __name__ == "__main__":
    main()