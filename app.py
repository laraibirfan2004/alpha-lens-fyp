import streamlit as st
from chatbot_gemini_advanced import InvestmentChatbot
from document_processor import DocumentProcessor
import os
from dotenv import load_dotenv
from PIL import Image

# Load environment variables
load_dotenv()

# Page config
try:
    # Ensure this path is correct for your local machine
    logo_img = Image.open("LOGO.png")
    page_icon = logo_img
except:
    page_icon = "📊"

st.set_page_config(
    page_title="Alpha Lens",
    page_icon=page_icon,
    layout="wide"
)

# --- CUSTOM WHITE THEME CSS ---
st.markdown("""
    <style>
    /* 1. MAIN LAYOUT & BACKGROUND */
    .stApp {
        background-color: #FFFFFF;
        color: #1F2937; /* Dark Gray/Black for text visibility */
    }
    
    /* 2. SIDEBAR */
    section[data-testid="stSidebar"] {
        background-color: #F9FAFB; /* Very light gray */
        border-right: 1px solid #E5E7EB;
    }
    
    /* 3. HEADERS */
    .main-header {
        font-family: 'Segoe UI', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        color: #12b982; /* The requested Green */
        margin-bottom: 0.5rem;
    }
    
    .sub-header {
        font-size: 1rem;
        color: #6B7280; /* Neutral Gray */
        margin-bottom: 2rem;
    }
    
    h1, h2, h3 {
        color: #111827 !important; /* Black headings */
    }

    /* 4. INPUT FIELDS */
    .stTextInput input, .stSelectbox div, .stMultiSelect div {
        background-color: #FFFFFF !important;
        color: #1F2937 !important;
        border: 1px solid #D1D5DB !important; /* Light Gray border */
        border-radius: 8px;
    }
    .stTextInput input:focus {
        border-color: #12b982 !important;
        box-shadow: 0 0 0 1px #12b982 !important;
    }
    
    /* Labels for inputs */
    .stTextInput label, .stSelectbox label {
        color: #374151 !important;
    }

    /* 5. BUTTONS (Matching your image) */
    .stButton>button {
        background-color: #12b982; /* Requested Color */
        color: #FFFFFF;
        border: none;
        border-radius: 8px; /* Rounded like the images */
        font-weight: 600;
        width: 100%;
        padding: 0.5rem 1rem;
        transition: all 0.3s;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
    }
    .stButton>button:hover {
        background-color: #0e9f6e; /* Slightly darker on hover */
        color: #FFFFFF;
        box-shadow: 0 4px 6px -1px rgba(18, 185, 130, 0.3);
    }
    
    /* 6. CHAT MESSAGES */
    .stChatMessage {
        background-color: #F3F4F6; /* Light gray bubbles */
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        color: #1F2937;
    }
    
    /* User message differentiation (optional tweaks depending on Streamlit version) */
    div[data-testid="stChatMessage"] {
        background-color: #F9FAFB;
    }

    /* 7. SUCCESS BOX */
    .success-box {
        background-color: #ECFDF5; /* Very light green background */
        color: #065F46; /* Dark green text */
        padding: 15px;
        border-radius: 8px;
        border: 1px solid #12b982;
        margin-top: 10px;
        margin-bottom: 20px;
        font-family: monospace;
    }
    
    /* 8. INFO BOX (When no doc uploaded) */
    .info-box {
        background-color: #FFFFFF;
        border: 1px dashed #9CA3AF;
        padding: 15px;
        border-radius: 8px;
        color: #6B7280;
        margin-bottom: 20px;
    }

    /* 9. EXPANDER */
    .streamlit-expanderHeader {
        color: #1F2937 !important;
        background-color: #FFFFFF !important;
    }
    </style>
    """, unsafe_allow_html=True)

# Initialize chatbot and document processor
@st.cache_resource
def init_chatbot():
    gemini_key = os.getenv("GEMINI_API_KEY")
    news_key = os.getenv("NEWS_API_KEY")
    
    if not gemini_key or not news_key:
        st.error("⚠️ Keys missing! Check .env file")
        st.stop()
    
    return InvestmentChatbot(gemini_key, news_key)

@st.cache_resource
def init_doc_processor():
    return DocumentProcessor()

chatbot = init_chatbot()
doc_processor = init_doc_processor()

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'document_uploaded' not in st.session_state:
    st.session_state.document_uploaded = False
if 'document_name' not in st.session_state:
    st.session_state.document_name = None

# --- SIDEBAR (Fixed Layout) ---
with st.sidebar:
    
    # --- NEW LOGO LAYOUT ---
    # Create two columns: 1 small (for logo), 3 wide (for text)
    logo_col, text_col = st.columns([1, 3])
    
    with logo_col:
        try:
            # Set width to 50px for small logo
            st.image("LOGO.png", width=50)
        except:
            st.warning("⚠️")
            
    with text_col:
        # UPDATED COLOR to #12b982
        st.markdown("""
            <h3 style='color: #12b982; margin: 0; padding-top: 8px; font-size: 1.6rem; white-space: nowrap;'>
                Alpha Lens
            </h3>
        """, unsafe_allow_html=True)
    
    # Subtitle underneath
    st.markdown("<p style='color: #6B7280; font-size: 0.8rem; margin-top: -10px;'>AI That Speaks Finance</p>", unsafe_allow_html=True)
    # -----------------------
    
    st.markdown("---")
    st.markdown("### **Navigation**")
    
    # 1. Upload Section
    with st.expander("📂 Upload Data", expanded=not st.session_state.document_uploaded):
        uploaded_file = st.file_uploader("Select File", type=['pdf', 'docx', 'txt'], label_visibility="collapsed")
        
        if uploaded_file:
            if st.button("Analyze File"):
                with st.spinner("Processing..."):
                    text, metrics = doc_processor.process_document(uploaded_file)
                    if text and not text.startswith("Error"):
                        context_msg = chatbot.set_document_context(text, uploaded_file.name, metrics)
                        st.session_state.document_uploaded = True
                        st.session_state.document_name = uploaded_file.name
                        st.session_state.messages.append({"role": "assistant", "content": f"✅ **File Analyzed**\n\n{context_msg}"})
                        st.rerun()
                    else:
                        st.error(text)

    # 2. Document Actions
    if st.session_state.document_uploaded:
        with st.expander("📝 Document Actions", expanded=True):
            if st.button("Generate Summary"):
                summary = chatbot.generate_document_summary()
                st.session_state.messages.append({"role": "assistant", "content": summary})
                st.rerun()
            
            if st.button("Clear Workspace"):
                chatbot.clear_document()
                st.session_state.document_uploaded = False
                st.session_state.document_name = None
                st.session_state.messages.append({"role": "assistant", "content": "Workspace cleared."})
                st.rerun()

    # 3. Market Tools
    with st.expander("🌍 Market Tools"):
        if st.button("Market Overview"):
            overview = chatbot.get_market_overview()
            st.session_state.messages.append({"role": "assistant", "content": overview})
            st.rerun()
        if st.button("Reset Chat"):
            st.session_state.messages = []
            chatbot.reset_conversation()
            st.rerun()

    # --- SAMPLE QUESTIONS ---
    st.markdown("---")
    st.markdown("### **💡 Quick Ask**")
    
    if st.session_state.document_uploaded:
        sample_questions = [
            "Summarize this document",
            "Key financial metrics?",
            "Main risks mentioned?",
            "Investment outlook?",
        ]
    else:
        sample_questions = [
            "Should I buy AAPL?",
            "Analyze TSLA stock",
            "Market sentiment?",
            "Long-term for GOOGL?",
        ]
    
    for question in sample_questions:
        if st.button(question, key=f"btn_{question}"):
            st.session_state.messages.append({"role": "user", "content": question})
            with st.spinner("Thinking..."):
                response = chatbot.get_response(question)
                st.session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()
            
    # --- ABOUT SECTION ---
    st.markdown("---")
    with st.expander("ℹ️ About Alpha Lens"):
        st.write("""
        **Powered By:**
        - 🤖 Gemini 2.5 Flash
        - 📊 Yahoo Finance
        
        **Team:**
        - Azlan Malik
        - Laraib Irfan
        - Khizra
        """)

# --- MAIN CONTENT ---

# Header
st.markdown('<div class="main-header">Alpha Lens Advisor</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">AI-Powered Financial Analysis & Document Insights</div>', unsafe_allow_html=True)

# Status Box
if st.session_state.document_uploaded:
    st.markdown(f"""
        <div class="success-box">
        ✅ Active Document: {st.session_state.document_name} | Ready for analysis
        </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
        <div class="info-box">
        ℹ️ System Ready. Please upload a document or ask a market question.
        </div>
    """, unsafe_allow_html=True)

# Chat Area
st.markdown("### **Advisor Chat**")

# Messages
for message in st.session_state.messages:
    role = message["role"]
    
    # Use logo.png for assistant avatar, default user icon for user
    if role == "assistant":
        avatar_icon = "LOGO.png" 
    else:
        avatar_icon = "👤"
        
    with st.chat_message(role, avatar=avatar_icon):
        st.markdown(message["content"])

# Input
placeholder = "Ask about the uploaded document..." if st.session_state.document_uploaded else "Ask about a stock (e.g., 'Analyze AAPL')..."
if prompt := st.chat_input(placeholder):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="LOGO.png"):
        with st.spinner("Thinking..."):
            response = chatbot.get_response(prompt)
            st.markdown(response)
    
    st.session_state.messages.append({"role": "assistant", "content": response})

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #6B7280; font-size: 0.8rem;'>
    Alpha Lens v2.0 | Air University | ⚠️ Educational Prototype
    </div>
""", unsafe_allow_html=True)
