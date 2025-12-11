import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import json # Added for better KYC JSON handling

# --- CONFIGURATION ---
REFERRAL_SCORER_URL = os.getenv("REFERRAL_SCORER_URL", "http://localhost:8002")
BI_ENGINE_URL = os.getenv("BI_ENGINE_URL", "http://localhost:8001")
SPI_ENGINE_URL = os.getenv("SPI_ENGINE_URL", "http://localhost:8000")

st.set_page_config(page_title="IntelliScore AI", layout="wide", initial_sidebar_state="expanded")

# --- CSS STYLING ---
st.markdown("""
<style>
    .main-header { font-size: 3rem; font-weight: bold; color: #1f77b4; text-align: center; margin-bottom: 1rem; }
    .stButton>button { width: 100%; }
    .stMetric label { font-size: 1.1rem; }
    .stMetric .value { font-size: 2rem; font-weight: bold; }
    .stMetric .delta { font-size: 1rem; }
</style>
""", unsafe_allow_html=True)

# --- API FUNCTIONS ---
def check_health(url, name):
    try:
        target = f"{url}/health"
        if "8000" in url: target = f"{url}/" 
        r = requests.get(target, timeout=1)
        return r.status_code == 200
    except:
        return False

def get_bi_data():
    try: return requests.get(f"{BI_ENGINE_URL}/api/v1/summary", timeout=5).json()
    except: return None

def query_bi_assistant(query):
    try:
        response = requests.post(f"{BI_ENGINE_URL}/api/v1/query", json={"query": query}, timeout=10)
        return response.json()
    except Exception as e:
        return {"answer": f"Connection Error to BI Engine: {str(e)}", "type": "text"}

def score_referral(data):
    try:
        url = f"{REFERRAL_SCORER_URL}/api/v1/score"
        response = requests.post(url, json=data, timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Error {response.status_code}: {response.text}"}
    except Exception as e:
        return {"error": f"Connection Failed: {str(e)}"}

def process_kyc_document(uploaded_file):
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        response = requests.post(f"{SPI_ENGINE_URL}/process-document", files=files, timeout=30)
        return response.json() if response.status_code == 200 else {"status": "error", "message": response.text}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# --- UI MODULES ---

# Updated show_dashboard function to prevent KeyError
# Updated show_dashboard function to prevent all crashes and syntax errors
def show_dashboard():
    st.title("📊 Executive Analytics Dashboard")
    data = get_bi_data()
    
    if not data:
        st.error("❌ Connection to BI Engine failed. Check service health.")
        return

    # Row 1: KPI Metrics 
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Revenue", f"${data.get('total_revenue', 0):,.0f}", "+15%")
    m2.metric("Referrals", data.get('total_referrals', 0), "+12%")
    m3.metric("Avg Deal Value", f"${data.get('avg_deal_value', 0):,.0f}")
    m4.metric("Conversion Rate", f"{data.get('conversion_rate', 0)*100:.1f}%")

    st.markdown("---")

    # Row 2: Trend and Distribution Charts
    c1, c2 = st.columns(2)
    
    # Monthly Trend Chart (Safe Check)
    with c1:
        st.subheader("📈 Monthly Revenue Trend")
        if 'monthly_trend' in data and data['monthly_trend'].get('labels') and data['monthly_trend'].get('values'):
            fig_line = px.line(x=data['monthly_trend']['labels'], y=data['monthly_trend']['values'], labels={'x':'Month', 'y':'Revenue ($)'}, line_shape='spline')
            fig_line.update_traces(fill='tozeroy', fillcolor='rgba(31, 119, 180, 0.2)')
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.warning("Trend data is missing or incomplete in the BI Engine response.")
    
    # Regional Distribution Chart (Safe Check)
    with c2:
        st.subheader("🎯 Regional Revenue Distribution")
        if 'region_revenue' in data and data['region_revenue']:
            reg_df = pd.DataFrame(list(data['region_revenue'].items()), columns=['Region', 'Revenue'])
            fig_pie = px.pie(reg_df, values='Revenue', names='Region', hole=0.3)
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.warning("Regional revenue data is missing in the BI Engine response.")

    # Row 3: Heatmap (Safe Check - ERROR LINE FIXED)
    st.subheader("🌡️ Product vs. Region Performance Heatmap (Volume)")
    if 'heatmap_data' in data and data['heatmap_data']:
        h_df = pd.DataFrame(data['heatmap_data'])
        # Handle case where the DataFrame might be too small to pivot safely
        if not h_df.empty:
            pivot = h_df.pivot(index='region', columns='product', values='value').fillna(0)
            
            fig_heat = px.imshow(pivot, text_auto=True, aspect="auto", 
                                 color_continuous_scale='plasma', 
                                 labels=dict(x="Product Category", y="Region", color="Volume"))
            st.plotly_chart(fig_heat, use_container_width=True)
        else:
             st.warning("Heatmap data is empty in the BI Engine response.")
    else:
        # This line is now safe and separate
        st.warning("Heatmap data is missing in the BI Engine response.")
        
def show_kyc_module():
    st.title("🆔 Smart KYC Verification")
    st.info("Upload official documents (CNIC, University Card) for AI-powered extraction.")
    
    col1, col2 = st.columns([1, 1.5])
    
    with col1:
        st.subheader("📤 Document Upload")
        uploaded_file = st.file_uploader("Choose an image or PDF", type=['jpg', 'jpeg', 'png'])
        
        if uploaded_file is not None:
            st.image(uploaded_file, caption="Uploaded Document Preview", use_container_width=True)
            if st.button("⚡ Extract Data", type="primary", use_container_width=True):
                with st.spinner("🤖 AI is reading the document..."):
                    result = process_kyc_document(uploaded_file)
                st.session_state['kyc_result'] = result

    with col2:
        st.subheader("📄 Extracted Identity Data")
        
        if 'kyc_result' in st.session_state:
            res = st.session_state['kyc_result']
            
            if res.get("status") == "success":
                data = res.get("data", {})
                
                # --- PROFESSIONAL DISPLAY ---
                st.success(f"✅ Extraction Successful! Type: {res.get('detected_type', 'Generic')}")
                
                # Use containers for better structure
                st.markdown("### 🔑 Key Fields")
                
                # Dynamic fields based on detection
                c1, c2 = st.columns(2)
                c1.metric("CNIC Number", data.get("cnic_number", "N/A"))
                c2.metric("Confidence", data.get("confidence", "N/A"))
                
                c3, c4 = st.columns(2)
                c3.metric("Document Type", res.get("detected_type", "N/A"))
                c4.metric("Extracted Name", data.get("name", "N/A"))

                with st.expander("🔍 View Raw JSON Response"):
                    st.json(res)
            else:
                st.error("❌ Processing Failed")
                st.code(res.get("message", "Unknown error occurred"))
        else:
            st.info("👈 Upload a document to see extracted identity details here.")

def show_bi_assistant():
    st.title("💬 Business Intelligence Assistant")
    st.write("Ask natural language questions to analyze your business data.")
    
    # Example Questions
    st.markdown("---")
    st.subheader("💡 Try these questions:")
    col_ex1, col_ex2 = st.columns(2)
    if col_ex1.button("What is the average deal value?"):
        st.session_state.query = "What is the average deal value?"
    if col_ex2.button("Which region has the highest revenue?"):
        st.session_state.query = "Which region has the highest revenue?"
    
    query = st.text_input("Enter your question:", value=st.session_state.get('query', ''), key='bi_query')
    
    if st.button("🔍 Query Engine", type="primary"):
        if not query:
            st.warning("Please enter a question.")
            return

        with st.spinner("Analyzing data and generating answer..."):
            res = query_bi_assistant(query)
            
            if res.get("type") == "text":
                st.chat_message("assistant").markdown(res['answer'])
            else:
                st.error("Error: Could not process query.")


def show_referral_scorer():
    # Reuse previous working scorer logic
    st.header("🎯 Referral Success Predictor (Connected to AI)")
    
    c1, c2, c3 = st.columns(3)
    with c1: income = st.number_input("Income ($)", 50000)
    with c2: loan = st.number_input("Loan Amount ($)", 10000)
    with c3: credit = st.slider("Credit Score", 300, 850, 700)
    
    if st.button("🔮 Predict Success", type="primary"):
        with st.spinner("Asking trained XGBoost model..."):
            payload = {
                "income": income, "loan_amount": loan, "client_credit_score": credit,
                "partner_tier": "Gold", "partner_region": "North", "product_category": "Loans",
                "client_income_level": "Medium", "deal_value": loan, "response_time_hours": 24,
                "documentation_completeness": 1.0, "commission_rate": 0.1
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

# --- MAIN LAYOUT ---
def main():
    st.markdown('<h1 class="main-header">🎯 IntelliScore AI</h1>', unsafe_allow_html=True)
    
    with st.sidebar:
        st.markdown("### 🏢 Enterprise Portal")
        st.markdown("---")
        
        # Service Status
        st.subheader("🔧 System Status")
        c1, c2 = st.columns(2)
        c1.metric("Scorer", "🟢" if check_health(REFERRAL_SCORER_URL, "Scorer") else "🔴")
        c2.metric("BI Engine", "🟢" if check_health(BI_ENGINE_URL, "BI") else "🔴")
        c3, c4 = st.columns(2)
        c3.metric("KYC", "🟢" if check_health(SPI_ENGINE_URL, "KYC") else "🔴")
        
        st.markdown("---")
        # Navigation
        page = st.radio("Navigate", ["📊 Dashboard", "💬 BI Assistant", "🆔 KYC Processing", "🎯 Referral Scorer"])

    if page == "📊 Dashboard":
        show_dashboard()
    elif page == "💬 BI Assistant":
        show_bi_assistant()
    elif page == "🆔 KYC Processing":
        show_kyc_module()
    elif page == "🎯 Referral Scorer":
        show_referral_scorer()

if __name__ == "__main__":
    # Initialize session state for query assistant persistence
    if 'bi_query' not in st.session_state:
        st.session_state['bi_query'] = ''
    main()