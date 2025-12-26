"""
ProChat - Professional AI Assistant
Optimized for free-tier Groq API with smart context management.
"""

import os
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Configuration
MAX_CONTEXT_MESSAGES = 10
CONTEXT_WARNING_THRESHOLD = 8

MODELS = {
    "llama-3.3-70b-versatile": "LLaMA 3.3 70B",
    "mixtral-8x7b-32768": "Mixtral 8x7B"
}

# Page Setup
st.set_page_config(
    page_title="ProChat",
    page_icon="💬",
    layout="centered"
)

# Clean UI styling
st.markdown("""
    <style>
    .stApp { 
        background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%); 
    }
    .app-header { 
        text-align: center;
        padding: 20px 0 30px 0;
    }
    .app-title { 
        font-size: 42px; 
        font-weight: 700; 
        color: #00d4ff;
        margin: 0;
        letter-spacing: 2px;
    }
    [data-testid="stChatMessage"] { 
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px;
        backdrop-filter: blur(10px);
    }
    .stChatInputContainer {
        border-top: 1px solid rgba(255, 255, 255, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# Initialize
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    st.error("⚠️ GROQ_API_KEY not found. Configure your .env file.")
    st.stop()

try:
    client = Groq(api_key=api_key)
except Exception as e:
    st.error(f"Failed to initialize: {str(e)}")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
with st.sidebar:
    st.markdown("### Settings")
    
    selected_model = st.selectbox(
        "Model",
        options=list(MODELS.keys()),
        format_func=lambda x: MODELS[x]
    )
    
    response_mode = st.radio(
        "Response Style",
        options=["Concise", "Detailed"]
    )
    
    st.divider()
    
    context_size = len(st.session_state.messages)
    st.caption(f"Messages: {context_size}/{MAX_CONTEXT_MESSAGES}")
    
    if context_size >= CONTEXT_WARNING_THRESHOLD:
        st.warning("⚠️ Context almost full. Consider clearing.")
    
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Main Interface
st.markdown('<div class="app-header"><h1 class="app-title">ProChat</h1></div>', unsafe_allow_html=True)

# Display conversation
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat Logic
if prompt := st.chat_input("Type your message..."):
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Enforce context limit
    if len(st.session_state.messages) > MAX_CONTEXT_MESSAGES:
        st.session_state.messages = st.session_state.messages[-MAX_CONTEXT_MESSAGES:]
    
    # System prompt
    system_prompt = {
        "Concise": "You are a professional AI assistant. Provide direct, concise answers. Keep responses clear and to the point.",
        "Detailed": "You are a professional AI assistant. Provide thorough explanations with reasoning when needed."
    }[response_mode]
    
    # Generate response
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""
        
        try:
            completion = client.chat.completions.create(
                model=selected_model,
                messages=[{"role": "system", "content": system_prompt}] + st.session_state.messages,
                stream=True,
                temperature=0.7,
                max_tokens=1024,
            )
            
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    full_response += chunk.choices[0].delta.content
                    response_placeholder.markdown(full_response + "▌")
            
            response_placeholder.markdown(full_response)
            st.session_state.messages.append({"role": "assistant", "content": full_response})
        
        except Exception as e:
            error_msg = str(e).lower()
            
            if "rate_limit" in error_msg or "429" in error_msg:
                st.error("⚠️ Rate limit reached. Please wait a moment.")
            elif "quota" in error_msg or "exceeded" in error_msg:
                st.error("⚠️ API quota exceeded. Check your Groq dashboard.")
            elif "authentication" in error_msg or "401" in error_msg:
                st.error("⚠️ Authentication failed. Check your API key.")
            else:
                st.error(f"⚠️ Error: {str(e)}")
            
            if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
                st.session_state.messages.pop()