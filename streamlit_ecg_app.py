# streamlit_ecg_app.py
import streamlit as st
import numpy as np
import pandas as pd
import tensorflow as tf
import joblib
import wfdb
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
import requests
import json
import sqlite3
import hashlib
import re
from datetime import datetime

from google import genai

client = genai.Client(api_key="AIzaSyBMStgKlfDN8hPzb4HBnfqqKyZmwD-2Ciw")

# Set page configuration
st.set_page_config(
    page_title="ECG Heart Disease Predictor",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database setup
def get_db_connection():
    """Get database connection with timeout"""
    conn = sqlite3.connect('users.db', timeout=10.0, check_same_thread=False)
    conn.execute('PRAGMA journal_mode=WAL')  # Write-Ahead Logging for better concurrency
    return conn

def init_database():
    """Initialize SQLite database for user authentication"""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        conn.commit()
    finally:
        conn.close()

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number"
    return True, "Password is valid"

def create_user(username, email, password):
    """Create a new user"""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                  (username, email, password_hash))
        conn.commit()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError as e:
        if 'username' in str(e):
            return False, "Username already exists"
        elif 'email' in str(e):
            return False, "Email already registered"
        return False, "Registration failed"
    except Exception as e:
        return False, f"Error: {str(e)}"
    finally:
        conn.close()

def authenticate_user(username, password):
    """Authenticate user credentials"""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute('SELECT id, username, email FROM users WHERE username = ? AND password_hash = ?',
                  (username, password_hash))
        user = c.fetchone()
        
        if user:
            # Update last login
            c.execute('UPDATE users SET last_login = ? WHERE id = ?',
                      (datetime.now(), user[0]))
            conn.commit()
            return True, {
                'id': user[0],
                'username': user[1],
                'email': user[2]
            }
        
        return False, None
    except Exception as e:
        return False, None
    finally:
        conn.close()

def login_page():
    """Display login page"""
    st.markdown('<h1 class="main-header">❤️ ECG Heart Disease Predictor</h1>', unsafe_allow_html=True)
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 🔐 Sign In")
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            col_a, col_b = st.columns(2)
            
            with col_a:
                submit = st.form_submit_button("Sign In", use_container_width=True, type="primary")
            with col_b:
                signup = st.form_submit_button("Create Account", use_container_width=True)
            
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    success, user_data = authenticate_user(username, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.user = user_data
                        st.success(f"Welcome back, {user_data['username']}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password")
            
            if signup:
                st.session_state.show_signup = True
                st.rerun()
        
        st.markdown("---")
        st.info("**Demo Credentials:**\nUsername: demo\nPassword: Demo@123")

def signup_page():
    """Display signup page"""
    st.markdown('<h1 class="main-header">❤️ ECG Heart Disease Predictor</h1>', unsafe_allow_html=True)
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 📝 Create Account")
        
        with st.form("signup_form"):
            username = st.text_input("Username", placeholder="Choose a username")
            email = st.text_input("Email", placeholder="Enter your email")
            password = st.text_input("Password", type="password", placeholder="Create a password")
            confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
            
            st.markdown("""
            **Password Requirements:**
            - At least 8 characters
            - One uppercase letter
            - One lowercase letter
            - One number
            """)
            
            col_a, col_b = st.columns(2)
            
            with col_a:
                submit = st.form_submit_button("Create Account", use_container_width=True, type="primary")
            with col_b:
                back = st.form_submit_button("Back to Sign In", use_container_width=True)
            
            if submit:
                if not username or not email or not password or not confirm_password:
                    st.error("Please fill in all fields")
                elif password != confirm_password:
                    st.error("Passwords do not match")
                elif not validate_email(email):
                    st.error("Invalid email format")
                else:
                    is_valid, msg = validate_password(password)
                    if not is_valid:
                        st.error(msg)
                    else:
                        success, message = create_user(username, email, password)
                        if success:
                            st.success(message)
                            st.info("Please sign in with your new account")
                            st.session_state.show_signup = False
                            st.balloons()
                        else:
                            st.error(message)
            
            if back:
                st.session_state.show_signup = False
                st.rerun()

# Initialize database
init_database()

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'show_signup' not in st.session_state:
    st.session_state.show_signup = False

# Create demo user if not exists
try:
    create_user('demo', 'demo@example.com', 'Demo@123')
except:
    pass

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        color: #FF4B4B;
        text-align: center;
        font-weight: bold;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .prediction-box {
        padding: 2rem;
        border-radius: 1rem;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .high-confidence {
        background-color: #d4edda;
        border-left: 5px solid #28a745;
    }
    .moderate-confidence {
        background-color: #fff3cd;
        border-left: 5px solid #ffc107;
    }
    .low-confidence {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
    }
    </style>
""", unsafe_allow_html=True)

# Load model and preprocessors
@st.cache_resource
def load_model_components():
    """Load all model components"""
    try:
        model = tf.keras.models.load_model('multimodal_ecg_heart_disease_model.keras')
        label_encoder = joblib.load('multimodal_label_encoder.pkl')
        class_names = joblib.load('multimodal_class_names.pkl')
        meta_scaler = joblib.load('metadata_scaler.pkl')
        num_imputer = joblib.load('metadata_num_imputer.pkl')
        cat_imputer = joblib.load('metadata_cat_imputer.pkl')
        
        return {
            'model': model,
            'label_encoder': label_encoder,
            'class_names': class_names,
            'meta_scaler': meta_scaler,
            'num_imputer': num_imputer,
            'cat_imputer': cat_imputer
        }
    except Exception as e:
        st.error(f"Error loading model: {e}")
        return None

# Preprocessing functions
def preprocess_ecg(ecg_signal):
    """Preprocess ECG signal"""
    if not isinstance(ecg_signal, np.ndarray):
        raise TypeError("ECG signal must be a numpy array")
    
    if len(ecg_signal.shape) != 2:
        raise ValueError(f"Expected 2D array, got shape {ecg_signal.shape}")
    
    # Ensure correct orientation
    if ecg_signal.shape[0] == 12 and ecg_signal.shape[1] != 12:
        ecg_signal = ecg_signal.T
    
    if ecg_signal.shape[1] != 12:
        raise ValueError(f"Expected 12 leads, got {ecg_signal.shape[1]} leads")
    
    # Resample if needed
    if ecg_signal.shape[0] != 1000:
        from scipy import signal
        ecg_signal = signal.resample(ecg_signal, 1000, axis=0)
    
    # Standardize per lead
    ecg_processed = np.zeros_like(ecg_signal, dtype=np.float32)
    for j in range(12):
        lead = ecg_signal[:, j]
        mean, std = np.mean(lead), np.std(lead)
        ecg_processed[:, j] = (lead - mean) / (std + 1e-8)
    
    return ecg_processed.reshape(1, 1000, 12)

def preprocess_metadata(age, sex, height, weight, components):
    """Preprocess patient metadata"""
    height_val = height if height is not None else np.nan
    weight_val = weight if weight is not None else np.nan
    
    metadata_numeric = np.array([[age, height_val, weight_val]])
    metadata_categorical = np.array([[sex]])
    
    # Impute and scale
    metadata_numeric = components['num_imputer'].transform(metadata_numeric)
    metadata_categorical = components['cat_imputer'].transform(metadata_categorical)
    numeric_scaled = components['meta_scaler'].transform(metadata_numeric)
    sex_encoded = (metadata_categorical[:, 0] == 1).astype(int).reshape(-1, 1)
    
    metadata_processed = np.concatenate([numeric_scaled, sex_encoded], axis=1)
    return metadata_processed.astype(np.float32)

def make_prediction(ecg_signal, age, sex, height, weight, components):
    """Make prediction"""
    ecg_processed = preprocess_ecg(ecg_signal)
    metadata_processed = preprocess_metadata(age, sex, height, weight, components)
    
    predictions = components['model'].predict(
        [ecg_processed, metadata_processed],
        verbose=0
    )
    
    predicted_class_idx = np.argmax(predictions[0])
    predicted_class = components['class_names'][predicted_class_idx]
    confidence = predictions[0][predicted_class_idx]
    
    class_probabilities = {
        components['class_names'][i]: float(predictions[0][i]) 
        for i in range(len(components['class_names']))
    }
    
    return predicted_class, confidence, class_probabilities

def plot_ecg_signals(ecg_data):
    """Plot ECG signals for all 12 leads"""
    lead_names = ['I', 'II', 'III', 'aVR', 'aVL', 'aVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6']
    
    fig = make_subplots(
        rows=4, cols=3,
        subplot_titles=lead_names,
        vertical_spacing=0.08,
        horizontal_spacing=0.05
    )
    
    for i in range(12):
        row = i // 3 + 1
        col = i % 3 + 1
        
        fig.add_trace(
            go.Scatter(
                y=ecg_data[:, i],
                mode='lines',
                line=dict(color='#FF4B4B', width=1),
                showlegend=False
            ),
            row=row, col=col
        )
    
    fig.update_xaxes(showticklabels=False)
    fig.update_yaxes(showticklabels=False)
    fig.update_layout(
        height=800,
        title_text="12-Lead ECG Signals",
        title_x=0.5,
        showlegend=False
    )
    
    return fig

def get_medical_recommendations_gemini(predicted_class, confidence, patient_info, api_key=None):
    """
    Get medical recommendations using Google Gemini API (Free tier)
    
    Args:
        predicted_class: The predicted diagnosis
        confidence: Confidence score
        patient_info: Dictionary with age, sex, height, weight
        api_key: Google Gemini API key
    """
    print(patient_info['age'])
    if not api_key:
        return None
    
    # Prepare the prompt
    prompt = f"""You are an expert cardiologist AI assistant. Based on the following ECG analysis results, provide detailed medical recommendations.

**ECG Analysis Results:**
- Diagnosis: {predicted_class}
- Confidence: {confidence:.1%}
- Patient Age: {patient_info['age']} years
- Patient Sex: {patient_info['sex']}
- Patient Height: {patient_info.get('height', 'Not provided')}
- Patient Weight: {patient_info.get('weight', 'Not provided')}
- Blood Pressure: {patient_info.get('systolic_bp', 'Not provided')}/{patient_info.get('diastolic_bp', 'Not provided')} mmHg
- Pulse Pressure: {patient_info.get('pulse_pressure', 'Not provided')} mmHg

**Diagnosis Descriptions:**
- NORM: Normal ECG
- MI: Myocardial Infarction (Heart Attack)
- STTC: ST/T Wave Changes
- CD: Conduction Disturbance
- HYP: Cardiac Hypertrophy

Please provide:

1. **Clinical Significance**: What does this diagnosis mean for the patient?

2. **Immediate Precautions**: What should the patient do immediately?

3. **Lifestyle Recommendations**: 
   - Diet modifications
   - Exercise recommendations
   - Activities to avoid

4. **Medical Follow-up**:
   - What tests should be done?
   - When to see a cardiologist?
   - Red flags to watch for

5. **Medication Considerations**: General categories of medications that might be relevant (not specific prescriptions)

6. **Long-term Management**: Ongoing care recommendations

Please keep the response professional, clear, and emphasize that this is general guidance and not a substitute for professional medical consultation.
"""
    
    try:
        url = f"https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash-001:generateContent?key={api_key}"

        headers = {
            "Content-Type": "application/json"
        }

        data = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "topK": 40,
                "topP": 0.95,
                "maxOutputTokens": 2048
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"}
            ]
        }

        # response = requests.post(url, headers=headers, json=data, timeout=30)
        response = client.models.generate_content(model="gemini-2.5-flash", contents={prompt})
        # print(response)

        if response:
            return response.text

        # if response:
        #     result = response.model_dump_json()
        #     print(result)
        #     # if (
        #     #     "candidates" in result and
        #     #     len(result["candidates"]) > 0 and
        #     #     "content" in result["candidates"][0] and
        #     #     "parts" in result["candidates"][0]["content"]
        #     # ):
        #     #     return result["candidates"][0]["content"]["parts"][0]["text"]

        #     return "No response generated. Please try again."

        return f"API Error: {response.status_code} - {response.text}"

    except Exception as e:
        return f"Error connecting to Gemini API: {str(e)}"


def get_emergency_guidelines(predicted_class):
    """Get emergency guidelines based on diagnosis"""
    
    emergency_info = {
        'MI': {
            'urgency': '🚨 EMERGENCY',
            'color': 'red',
            'actions': [
                'Call emergency services (911) immediately',
                'Chew aspirin (if not allergic)',
                'Stay calm and rest',
                'Do not drive yourself to hospital',
                'Have someone stay with the patient'
            ]
        },
        'STTC': {
            'urgency': '⚠️ URGENT',
            'color': 'orange',
            'actions': [
                'Schedule appointment with cardiologist within 24-48 hours',
                'Avoid strenuous activity',
                'Monitor for chest pain or shortness of breath',
                'Keep a log of any symptoms',
                'Have blood pressure checked'
            ]
        },
        'CD': {
            'urgency': '⚠️ IMPORTANT',
            'color': 'orange',
            'actions': [
                'See cardiologist within 1-2 weeks',
                'Monitor heart rate and rhythm',
                'Avoid excessive caffeine',
                'Report any dizziness or fainting',
                'May need Holter monitor test'
            ]
        },
        'HYP': {
            'urgency': '📋 NON-URGENT',
            'color': 'blue',
            'actions': [
                'Schedule routine cardiology appointment',
                'Blood pressure monitoring recommended',
                'Consider echocardiogram',
                'Lifestyle modifications (diet, exercise)',
                'Regular follow-up every 3-6 months'
            ]
        },
        'NORM': {
            'urgency': '✅ NORMAL',
            'color': 'green',
            'actions': [
                'Maintain healthy lifestyle',
                'Regular exercise (30 min/day)',
                'Balanced diet',
                'Annual check-ups',
                'Monitor cardiovascular risk factors'
            ]
        }
    }
    
    return emergency_info.get(predicted_class, emergency_info['NORM'])

# Main app
def main():
    # User profile in sidebar
    with st.sidebar:
        st.markdown("---")
        st.markdown(f"### 👤 Logged in as: **{st.session_state.user['username']}**")
        st.markdown(f"📧 {st.session_state.user['email']}")
        
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user = None
            st.success("Logged out successfully!")
            st.rerun()
        
        st.markdown("---")
    
    # Header
    st.markdown('<h1 class="main-header">❤️ ECG Heart Disease Predictor</h1>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Load model
    components = load_model_components()
    
    if components is None:
        st.error("⚠️ Failed to load model. Please ensure all model files are in the same directory.")
        return
    
    st.success("✅ Model loaded successfully!")
    
    # Sidebar - Patient Information
    with st.sidebar:
        st.header("👤 Patient Information")
        
        age = st.number_input(
            "Age (years)",
            min_value=1,
            max_value=120,
            value=50,
            help="Enter patient's age"
        )
        
        sex = st.selectbox(
            "Sex",
            options=["Male", "Female"],
            help="Select patient's biological sex"
        )
        sex_encoded = 1 if sex == "Male" else 0
        
        # st.markdown("---")
        # st.subheader("Optional Information")
        
        # height_checkbox = st.checkbox("Provide Height")
        # height = 0
        # if height_checkbox:
        height = st.number_input(
                "Height (cm)",
                min_value=50,
                max_value=250,
                value=170,
                help="Enter patient's height in centimeters"
            )
        
        # weight_checkbox = st.checkbox("Provide Weight")
        # weight = 0
        # if weight_checkbox:
        weight = st.number_input(
                "Weight (kg)",
                min_value=20,
                max_value=300,
                value=70,
                help="Enter patient's weight in kilograms"
            )
        
        st.markdown("---")
        st.subheader("🩺 Vital Signs")
        
        systolic_bp = st.number_input(
            "Systolic BP (mmHg)",
            min_value=70,
            max_value=250,
            value=120,
            help="Enter systolic blood pressure (normal: 90-120 mmHg)"
        )
        
        diastolic_bp = st.number_input(
            "Diastolic BP (mmHg)",
            min_value=40,
            max_value=150,
            value=80,
            help="Enter diastolic blood pressure (normal: 60-80 mmHg)"
        )
        
        # Calculate and display pulse pressure
        pulse_pressure = systolic_bp - diastolic_bp
        if pulse_pressure < 30 or pulse_pressure > 60:
            st.warning(f"⚠️ Pulse Pressure: {pulse_pressure} mmHg (Normal: 30-60)")
        else:
            st.info(f"✓ Pulse Pressure: {pulse_pressure} mmHg")
        
        # st.markdown("---")
        # st.subheader("🤖 AI Medical Insights")
        
        # enable_ai = st.checkbox("Enable AI Recommendations", value=False)
        
        gemini_api_key = 'AIzaSyBMStgKlfDN8hPzb4HBnfqqKyZmwD-2Ciw'
        # if enable_ai:
        #     st.info("💡 Get your free API key from [Google AI Studio](https://makersuite.google.com/app/apikey)")
        #     gemini_api_key = st.text_input(
        #         "Gemini API Key",
        #         type="password",
        #         help="Enter your Google Gemini API key for AI-powered recommendations"
        #     )
        
        # st.markdown("---")
        # st.info("💡 Height and weight are optional. The model will use median values if not provided.")
    
    # Main content - ECG Data Input
    st.header("📊 ECG Data Input")
    
    # input_method = st.radio(
    #     "Select ECG Input Method:",
    #     options=["Upload CSV/TXT File", "Upload WFDB Files (.dat/.hea)", "Use Random Test Sample"],
    #     horizontal=True
    # )
    
    ecg_data = None
    
    st.info("📄 Upload both .dat and .hea files from PTB-XL dataset")
        
    col1, col2 = st.columns(2)
        
    with col1:
        dat_file = st.file_uploader("Upload .dat file", type=['dat'])
    with col2:
        hea_file = st.file_uploader("Upload .hea file", type=['hea'])
        
    if dat_file and hea_file:
        try:
                import tempfile
                import os
                
                # Extract the base filename (without extension)
                base_name = dat_file.name.rsplit('.', 1)[0]
                
                with tempfile.TemporaryDirectory() as tmpdir:
                    # Save files with their original base name
                    dat_path = os.path.join(tmpdir, dat_file.name)
                    hea_path = os.path.join(tmpdir, hea_file.name)
                    
                    with open(dat_path, 'wb') as f:
                        f.write(dat_file.getvalue())
                    with open(hea_path, 'wb') as f:
                        f.write(hea_file.getvalue())
                    
                    # Read using the base name (without extension)
                    record = wfdb.rdrecord(os.path.join(tmpdir, base_name))
                    ecg_data = record.p_signal
                    
                st.success(f"✅ WFDB files loaded successfully! Shape: {ecg_data.shape}")
        except Exception as e:
                st.error(f"❌ Error loading WFDB files: {e}")
                import traceback
                st.code(traceback.format_exc())
    
    # Display ECG if loaded
    if ecg_data is not None:
        st.markdown("---")
        st.subheader("📈 ECG Visualization")
        
        with st.spinner("Plotting ECG signals..."):
            fig = plot_ecg_signals(ecg_data)
            st.plotly_chart(fig, use_container_width=True)
        
        # Prediction button
        st.markdown("---")
        if st.button("🔬 Analyze ECG", type="primary", use_container_width=True):
            with st.spinner("Analyzing ECG data..."):
                try:
                    predicted_class, confidence, class_probabilities = make_prediction(
                        ecg_data, age, sex_encoded, height, weight, components
                    )
                    
                    # Display results
                    st.markdown("---")
                    st.header("📋 Analysis Results")
                    
                    # Determine confidence level and styling
                    if confidence > 0.8:
                        conf_class = "high-confidence"
                        conf_level = "HIGH ✅"
                        conf_msg = "The model is highly confident in this diagnosis."
                    elif confidence > 0.6:
                        conf_class = "moderate-confidence"
                        conf_level = "MODERATE ⚠️"
                        conf_msg = "Consider additional clinical correlation."
                    else:
                        conf_class = "low-confidence"
                        conf_level = "LOW ⚠️⚠️"
                        conf_msg = "Strong recommendation for clinical review and additional tests."
                    
                    if confidence > 0.8:
                        st.success("🎯 High Confidence Prediction")
                    elif confidence > 0.6:
                        st.warning("⚠️ Moderate Confidence Prediction")
                    else:
                        st.error("⚠️⚠️ Low Confidence Prediction")
                        
                    # Main prediction box
                    # st.markdown(f'<div class="prediction-box {conf_class}">', unsafe_allow_html=True)
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.metric("Primary Diagnosis", predicted_class)
                        
                        # Class descriptions
                        descriptions = {
                            'NORM': 'Normal ECG - No significant abnormalities',
                            'MI': 'Myocardial Infarction - Heart muscle damage',
                            'STTC': 'ST/T Change - ST segment or T wave abnormalities',
                            'CD': 'Conduction Disturbance - Electrical conduction issues',
                            'HYP': 'Hypertrophy - Heart muscle wall thickening'
                        }
                        st.info(descriptions.get(predicted_class, 'Unknown condition'))
                    
                    with col2:
                        st.metric("Confidence", f"{confidence:.1%}")
                        st.metric("Confidence Level", conf_level)
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    st.warning(conf_msg)
                    
                    # Probability distribution
                    st.subheader("📊 Probability Distribution")
                    
                    sorted_probs = sorted(class_probabilities.items(), key=lambda x: x[1], reverse=True)
                    
                    for class_name, prob in sorted_probs:
                        st.metric(class_name, f"{prob:.1%}")
                        st.progress(prob)
                    
                    # Patient summary
                    st.markdown("---")
                    st.subheader("👤 Patient Summary")
                    
                    col1, col2, col3, col4, col5 = st.columns(5)
                    
                    with col1:
                        st.metric("Age", f"{age} years")
                    with col2:
                        st.metric("Sex", sex)
                    with col3:
                        st.metric("Height", f"{height} cm")
                    with col4:
                        st.metric("Weight", f"{weight} kg")
                    with col5:
                        st.metric("BP", f"{systolic_bp}/{diastolic_bp}")
                    
                    # Emergency Guidelines
                    st.markdown("---")
                    st.subheader("🚨 Immediate Action Guidelines")
                    
                    patient_info = {
                        'age': age,
                        'sex': sex,
                        'height': height,
                        'weight': weight,
                        'systolic_bp': systolic_bp,
                        'diastolic_bp': diastolic_bp,
                        'pulse_pressure': pulse_pressure
                    }
                    
                    emergency_info = get_emergency_guidelines(predicted_class)
                    
                    if emergency_info['color'] == 'red':
                        st.error(f"**{emergency_info['urgency']}**")
                    elif emergency_info['color'] == 'orange':
                        st.warning(f"**{emergency_info['urgency']}**")
                    elif emergency_info['color'] == 'green':
                        st.success(f"**{emergency_info['urgency']}**")
                    else:
                        st.info(f"**{emergency_info['urgency']}**")
                    
                    st.markdown("**Recommended Actions:**")
                    for action in emergency_info['actions']:
                        st.markdown(f"- {action}")
                    
                    # AI-Powered Medical Recommendations
                    if gemini_api_key:
                        st.markdown("---")
                        st.subheader("🤖 AI-Powered Medical Recommendations")
                        
                        with st.spinner("Generating personalized medical insights..."):
                            recommendations = get_medical_recommendations_gemini(
                                predicted_class, 
                                confidence, 
                                patient_info,
                                gemini_api_key
                            )
                            print(recommendations)
                        
                        if recommendations and not recommendations.startswith("Error") and not recommendations.startswith("API Error"):
                            st.markdown(recommendations)
                            
                            # Download button for recommendations
                            st.download_button(
                                label="📥 Download Recommendations",
                                data=recommendations,
                                file_name=f"ecg_recommendations_{predicted_class}.txt",
                                mime="text/plain"
                            )
                        else:
                            st.error(recommendations or "Failed to generate recommendations. Please check your API key.")
                    elif not gemini_api_key:
                        st.warning("⚠️ Gemini API key Expired")
                    
                    # General Health Tips
                    st.markdown("---")
                    st.subheader("💊 General Health Tips")
                    
                    general_tips = {
                        'NORM': [
                            "Maintain a heart-healthy diet rich in fruits, vegetables, and whole grains",
                            "Exercise regularly (150 minutes of moderate activity per week)",
                            "Keep blood pressure and cholesterol in check",
                            "Avoid smoking and limit alcohol consumption",
                            "Manage stress through relaxation techniques"
                        ],
                        'MI': [
                            "THIS IS A MEDICAL EMERGENCY - Seek immediate medical attention",
                            "Do not delay treatment - time is critical",
                            "After treatment: Cardiac rehabilitation is essential",
                            "Strict medication compliance",
                            "Significant lifestyle changes required"
                        ],
                        'STTC': [
                            "Reduce sodium intake to manage blood pressure",
                            "Monitor symptoms: chest pain, shortness of breath",
                            "Avoid excessive caffeine and stimulants",
                            "Regular cardiology follow-up is important",
                            "Stress management and adequate sleep"
                        ],
                        'CD': [
                            "Avoid excessive caffeine, alcohol, and stimulants",
                            "Monitor heart rate and rhythm regularly",
                            "Report symptoms: dizziness, fainting, palpitations",
                            "May require cardiac monitoring devices",
                            "Follow cardiologist's medication plan strictly"
                        ],
                        'HYP': [
                            "Control blood pressure through diet and exercise",
                            "Reduce salt intake (<2000mg sodium/day)",
                            "Regular aerobic exercise (with doctor's clearance)",
                            "Weight management if overweight",
                            "Regular monitoring and follow-up"
                        ]
                    }
                    
                    tips = general_tips.get(predicted_class, general_tips['NORM'])
                    for tip in tips:
                        st.markdown(f"- {tip}")
                    
                    # Disclaimer
                    st.markdown("---")
                    st.error("""
                        ⚠️ **IMPORTANT DISCLAIMER**
                        
                        This is a computer-aided diagnosis tool for research purposes only. 
                        Always consult with qualified healthcare professionals for medical decisions.
                        This tool should NOT be used as the sole basis for clinical diagnosis or treatment.
                        
                        AI-generated recommendations are for informational purposes only and should be 
                        verified by a licensed healthcare provider.
                    """)
                    
                except Exception as e:
                    st.error(f"❌ Error during prediction: {e}")
                    import traceback
                    st.code(traceback.format_exc())
    
    # Footer
    st.markdown("---")
    st.markdown("""
        <div style='text-align: center; color: #666;'>
            <p>Multi-Modal ECG Heart Disease Predictor | Powered by TensorFlow & Streamlit</p>
            <p>Model: Residual CNN + Metadata Fusion with Attention Mechanism</p>
        </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    # Check authentication status
    if not st.session_state.authenticated:
        if st.session_state.show_signup:
            signup_page()
        else:
            login_page()
    else:
        main()