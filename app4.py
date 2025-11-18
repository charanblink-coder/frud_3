import streamlit as st
import pandas as pd
import joblib
import numpy as np
import os
import re
import time
from datetime import datetime

# ------------------------------------
# CONFIG & CSS (Blue/White Theme)
# ------------------------------------
st.set_page_config(page_title="Credit Fraud Detection", page_icon="💳", layout="wide")

def load_custom_css():
    st.markdown("""
    <style>
        /* Global Settings - Blue & White Theme */
        .stApp {
            background: linear-gradient(135deg, #F0F8FF 0%, #FFFFFF 100%);
            color: #1E3A8A; /* Dark Blue Text */
            font-family: 'Helvetica Neue', sans-serif;
        }
        
        /* Headings and Labels */
        h1, h2, h3, p, label, .stTextInput > label {
            color: #0f172a !important; /* Very Dark Blue/Black for readability */
            font-weight: 600 !important;
        }

        /* Input Fields */
        .stTextInput > div > div > input {
            background-color: #FFFFFF;
            color: #1E3A8A;
            border: 1px solid #93C5FD; /* Blue Border */
            border-radius: 8px;
        }
        .stTextInput > div > div > input:focus {
            border-color: #2563EB;
            box-shadow: 0 0 5px rgba(37, 99, 235, 0.3);
        }

        /* Standard Buttons */
        div.stButton > button {
            background-color: #2563EB;
            color: white;
            border-radius: 8px;
            border: none;
            padding: 10px 20px;
            font-weight: bold;
            transition: all 0.3s ease;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        div.stButton > button:hover {
            background-color: #1D4ED8;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
        }

        /* SELECTION BLOCKS (Big Buttons) */
        /* We target specific buttons by their unique properties if needed, 
           but here we apply a style for large buttons in columns */
        
        div.stButton > button p {
            font-size: 1.2rem;
        }

        /* Navigation Bar */
        .nav-container {
            display: flex;
            justify-content: space-between;
            padding: 1rem;
            background: white;
            border-bottom: 1px solid #e5e7eb;
            margin-bottom: 2rem;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }

        /* TABS STYLING (Fixing Visibility) */
        .stTabs [data-baseweb="tab-list"] {
            gap: 10px;
            background-color: rgba(255, 255, 255, 0.5);
            padding: 10px;
            border-radius: 10px;
        }
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            white-space: pre-wrap;
            background-color: #FFFFFF;
            border-radius: 8px;
            color: #475569; /* Dark Slate Grey for inactive text */
            font-weight: bold;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .stTabs [aria-selected="true"] {
            background-color: #EFF6FF !important;
            color: #2563EB !important; /* Bright Blue for active text */
            border: 2px solid #2563EB;
        }
        
        /* Alerts */
        .stAlert {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
        }

    </style>
    """, unsafe_allow_html=True)

# ------------------------------------
# HELPER: RERUN
# ------------------------------------
def safe_rerun():
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()

# ------------------------------------
# HELPER: SPLASH SCREEN
# ------------------------------------
def show_splash_screen():
    if "splash_shown" not in st.session_state:
        splash = st.empty()
        with splash.container():
            st.markdown("""
            <div style="height: 100vh; display: flex; flex-direction: column; justify-content: center; align-items: center; background-color: #FFFFFF;">
                <h1 style="font-size: 5rem; margin-bottom: 0;">🛡️</h1>
                <h1 style="color: #1E3A8A; font-size: 3rem;">Credit Fraud Detection</h1>
                <p style="color: #64748B; font-size: 1.2rem;">Initializing Secure Gateway...</p>
            </div>
            """, unsafe_allow_html=True)
            time.sleep(2)
        splash.empty()
        st.session_state["splash_shown"] = True

# ------------------------------------
# HELPER: VALIDATION & MOCK MODEL
# ------------------------------------
def is_valid_luhn(card_number):
    card_number = re.sub(r'\D', '', card_number)
    if not card_number: return False
    n_digits = len(card_number)
    n_sum = 0
    is_second = False
    for i in range(n_digits - 1, -1, -1):
        d = int(card_number[i])
        if is_second: d = d * 2
        n_sum += d // 10
        n_sum += d % 10
        is_second = not is_second
    return n_sum % 10 == 0

def validate_expiry(expiry_str):
    try:
        if not re.match(r"^(0[1-9]|1[0-2])\/\d{2}$", expiry_str): return False, "Format MM/YY"
        exp_month, exp_year = map(int, expiry_str.split('/'))
        exp_year += 2000
        current_date = datetime.now()
        exp_date = datetime(exp_year, exp_month, 1)
        if exp_date < datetime(current_date.year, current_date.month, 1): return False, "Expired"
        return True, "Valid"
    except: return False, "Invalid Date"

class MockModel:
    def predict(self, data): return np.random.choice([0, 1], size=len(data), p=[0.95, 0.05])
    def predict_proba(self, data):
        n = len(data)
        p1 = np.random.uniform(0, 1, n)
        p0 = 1 - p1
        return np.column_stack((p0, p1))

# ------------------------------------
# 1. AUTHENTICATION PAGE
# ------------------------------------
def auth_page():
    c1, c2, c3 = st.columns([1, 1.5, 1])
    
    with c2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 30px; padding: 20px; background: white; border-radius: 15px; box-shadow: 0 4px 20px rgba(0,0,0,0.05);">
            <h1 style="font-size: 4rem; margin-bottom: 10px;">💳</h1>
            <h2 style="color: #1E3A8A; font-weight: 800;">System Access</h2>
            <p style="color: #64748B;">Credit Fraud Detection Portal</p>
        </div>
        """, unsafe_allow_html=True)

        # Tabs with improved contrast
        tab_login, tab_signup = st.tabs(["🔑 Login", "📝 Sign Up"])

        with tab_login:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                st.markdown("<br>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Login ➜", use_container_width=True)

                if submitted:
                    users = st.session_state.get("users", {"admin": "1234"})
                    if username in users and users[username] == password:
                        with st.spinner("Authenticating..."):
                            time.sleep(0.8)
                        st.session_state["logged_in"] = True
                        st.session_state["current_user"] = username
                        st.session_state["app_mode"] = "selection"
                        safe_rerun()
                    else:
                        st.error("❌ Credentials Invalid")

        with tab_signup:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.form("signup_form"):
                col_a, col_b = st.columns(2)
                with col_a:
                    email = st.text_input("Email ID")
                    new_user = st.text_input("New Username")
                with col_b:
                    new_pass = st.text_input("New Password", type="password")
                    confirm_pass = st.text_input("Confirm Password", type="password")
                
                st.markdown("<br>", unsafe_allow_html=True)
                register = st.form_submit_button("Create Account ✨", use_container_width=True)

                if register:
                    if not email or not new_user or not new_pass:
                        st.error("Please fill all fields")
                    elif new_pass != confirm_pass:
                        st.error("Passwords do not match")
                    elif "users" in st.session_state and new_user in st.session_state["users"]:
                        st.error("Username already taken")
                    else:
                        if "users" not in st.session_state:
                            st.session_state["users"] = {"admin": "1234"}
                        st.session_state["users"][new_user] = new_pass
                        st.success("✅ ID Created! Switch to Login tab.")

# ------------------------------------
# 2. SELECTION DASHBOARD (Integrated Blocks)
# ------------------------------------
def selection_page():
    # Navbar
    st.markdown(f"""
    <div class="nav-container">
        <div style="font-weight: bold; font-size: 1.4rem; color: #1E3A8A; display: flex; align-items: center;">
            <span style="margin-right: 10px;">💳</span> Credit Fraud Detection
        </div>
        <div style="color: #64748B; background: #F1F5F9; padding: 5px 15px; border-radius: 20px;">
            👤 {st.session_state.get('current_user', 'Admin')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<h2 style='text-align: center; margin-bottom: 40px;'>Select Operation Mode</h2>", unsafe_allow_html=True)
    
    # Custom CSS to make these specific buttons look like blocks
    st.markdown("""
    <style>
    /* Target the buttons in the main columns */
    div[data-testid="column"] button {
        height: 250px !important;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        background: white !important;
        color: #1E3A8A !important;
        border: 2px solid #E2E8F0 !important;
        box-shadow: 0 10px 25px rgba(0,0,0,0.05) !important;
    }
    div[data-testid="column"] button:hover {
        border-color: #2563EB !important;
        background: #EFF6FF !important;
        transform: translateY(-5px);
    }
    div[data-testid="column"] button p {
        font-size: 1.5rem !important;
    }
    </style>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")

    with col1:
        # The Button IS the block
        if st.button("⚡\n\nREAL-TIME SCAN\n\nManual Entry & Checks", use_container_width=True):
            st.session_state["app_mode"] = "manual"
            safe_rerun()

    with col2:
        # The Button IS the block
        if st.button("📂\n\nBATCH ANALYSIS\n\nUpload CSV Files", use_container_width=True):
            st.session_state["app_mode"] = "batch"
            safe_rerun()
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    if st.button("🔒 Logout", type="primary"):
        st.session_state["logged_in"] = False
        safe_rerun()

# ------------------------------------
# 3. INSTANT CHECK
# ------------------------------------
def instant_check_page(model, model_columns):
    c1, c2 = st.columns([1, 8])
    with c1:
        if st.button("⬅️ Back"):
            st.session_state["app_mode"] = "selection"
            safe_rerun()
    
    st.markdown("## ⚡ Real-time Transaction Scanner")
    st.markdown("---")

    with st.container():
        st.markdown('<div style="background: white; padding: 30px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.05);">', unsafe_allow_html=True)
        
        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.markdown("#### 💳 Card Information")
            card_number = st.text_input("Card Number", placeholder="0000 0000 0000 0000", max_chars=19)
            card_name = st.text_input("Cardholder Name")
            
            c_exp, c_cvv = st.columns(2)
            with c_exp:
                expiry = st.text_input("Expiry", placeholder="MM/YY", max_chars=5)
            with c_cvv:
                cvv = st.text_input("CVV", type="password", max_chars=4)

        with col_right:
            st.markdown("#### 💸 Transaction Details")
            amount = st.number_input("Amount ($)", min_value=0.0, value=150.0, step=10.0)
            time_seconds = st.number_input("Time (seconds)", min_value=0, value=3600)
            st.info("System applies AI model on simulated PCA features.")

        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🛡️ Validate & Scan Transaction", use_container_width=True):
            with st.spinner("Processing..."):
                time.sleep(1) 
            
            errors = []
            if not is_valid_luhn(card_number): errors.append("Invalid Card Number (Luhn Check Failed)")
            is_valid_date, date_msg = validate_expiry(expiry)
            if not is_valid_date: errors.append(f"Invalid Expiry: {date_msg}")
            if not re.match(r"^\d{3,4}$", cvv): errors.append("Invalid CVV")

            if errors:
                for e in errors: st.error(f"❌ {e}")
            else:
                input_data = {"Amount": amount, "Time": time_seconds}
                data = pd.DataFrame([input_data])
                
                if 'Time' in data.columns:
                    data['Time_Hour'] = (pd.to_timedelta(data['Time'], unit='s').dt.components.hours).astype(int)
                    data = data.drop('Time', axis=1)
                
                df_proc = pd.DataFrame(index=[0])
                for c in model_columns:
                    df_proc[c] = data[c] if c in data.columns else 0
                df_proc = df_proc[model_columns]

                pred = model.predict(df_proc)[0]
                proba = model.predict_proba(df_proc)[0][1]

                if pred == 1:
                    st.error("🚨 FRAUD DETECTED")
                    st.metric("Risk Level", f"{proba:.2%}", "CRITICAL", delta_color="inverse")
                else:
                    st.balloons()
                    st.success("✅ TRANSACTION APPROVED")
                    st.metric("Safety Score", f"{(1-proba):.2%}", "SECURE")
        
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------
# 4. BATCH UPLOAD
# ------------------------------------
def batch_upload_page(model, model_columns):
    c1, c2 = st.columns([1, 8])
    with c1:
        if st.button("⬅️ Back"):
            st.session_state["app_mode"] = "selection"
            safe_rerun()
            
    st.markdown("## 📂 Batch File Analysis")
    st.markdown("---")
    
    uploaded_file = st.file_uploader("Upload Transaction Log (CSV)", type=["csv"])

    if uploaded_file:
        data = pd.read_csv(uploaded_file)
        st.dataframe(data.head(), use_container_width=True)
        
        if st.button("🚀 Run Batch AI Analysis", use_container_width=True):
            progress_bar = st.progress(0)
            for i in range(100):
                time.sleep(0.01) 
                progress_bar.progress(i + 1)
            
            display_data = data.copy()
            if 'Time' in data.columns:
                data['Time_Hour'] = (pd.to_timedelta(data['Time'], unit='s').dt.components.hours).astype(int)
                data = data.drop('Time', axis=1)
            
            data_to_predict = pd.DataFrame(index=data.index)
            for col in model_columns:
                data_to_predict[col] = data[col] if col in data.columns else 0
            data_to_predict = data_to_predict[model_columns]

            preds = model.predict(data_to_predict)
            display_data['Prediction'] = ['Fraud' if p == 1 else 'Safe' for p in preds]
            
            fraud_cases = display_data[display_data['Prediction'] == 'Fraud']
            
            st.markdown("### 📊 Analysis Report")
            k1, k2, k3 = st.columns(3)
            k1.metric("Total Transactions", len(display_data))
            k2.metric("Safe Transactions", len(display_data) - len(fraud_cases))
            k3.metric("Fraud Detected", len(fraud_cases), delta_color="inverse")

            if not fraud_cases.empty:
                st.error(f"⚠️ Found {len(fraud_cases)} suspicious transactions.")
                st.dataframe(fraud_cases, use_container_width=True)
            else:
                st.success("All transactions look clean.")
                st.balloons()

# ------------------------------------
# MAIN APP ENTRY
# ------------------------------------
def main():
    load_custom_css()
    show_splash_screen()
    
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
    if "app_mode" not in st.session_state:
        st.session_state["app_mode"] = "selection"
    if "users" not in st.session_state:
        st.session_state["users"] = {"admin": "1234"}

    try:
        if os.path.exists("fraud_model.joblib") and os.path.exists("model_columns.joblib"):
            model = joblib.load("fraud_model.joblib")
            model_columns = joblib.load("model_columns.joblib")
        else:
            model = MockModel()
            model_columns = [f"V{i}" for i in range(1, 29)] + ["Amount", "Time_Hour"]
    except:
        model = MockModel()
        model_columns = []

    if not st.session_state["logged_in"]:
        auth_page()
    else:
        if st.session_state["app_mode"] == "selection":
            selection_page()
        elif st.session_state["app_mode"] == "manual":
            instant_check_page(model, model_columns)
        elif st.session_state["app_mode"] == "batch":
            batch_upload_page(model, model_columns)

if __name__ == "__main__":
    main()