import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-flash-latest"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

if not API_KEY:
    st.error("⚠️ GEMINI_API_KEY not found. Create a `.env` file with your key.")
    st.stop()

# --- Page setup ---
st.set_page_config(page_title="Dhirwani AI Chat", page_icon="🤖", layout="centered")
st.title("🤖 Dhirwani AI Chat")
st.caption("Powered by Google Gemini")

# --- Session state for chat history ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Render existing chat messages ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Handle new user input ---
if prompt := st.chat_input("Type your message..."):
    # Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Build conversation history for Gemini
    gemini_history = []
    for msg in st.session_state.messages:
        role = "user" if msg["role"] == "user" else "model"
        gemini_history.append({"role": role, "parts": [{"text": msg["content"]}]})

    # Get Gemini response via REST API
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                resp = requests.post(
                    API_URL,
                    headers={
                        "Content-Type": "application/json",
                        "X-goog-api-key": API_KEY,
                    },
                    json={"contents": gemini_history},
                    timeout=60,
                )
                resp.raise_for_status()
                data = resp.json()
                reply = data["candidates"][0]["content"]["parts"][0]["text"]
            except requests.exceptions.HTTPError as e:
                reply = f"❌ API Error {resp.status_code}: {resp.text}"
            except Exception as e:
                reply = f"❌ Error: {e}"

        st.markdown(reply)

    # Save assistant reply
    st.session_state.messages.append({"role": "assistant", "content": reply})
