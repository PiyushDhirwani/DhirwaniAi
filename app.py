import os

import requests
import streamlit as st
from dotenv import load_dotenv

from db import (
    create_chat,
    get_all_chats,
    update_chat_title,
    delete_chat,
    add_message,
    get_messages,
    get_active_memories,
)
from embeddings import store_embedding, search_messages
from memory import build_system_context, should_extract_memories, extract_and_save_memories

load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-flash-latest"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

# --- Page setup ---
st.set_page_config(page_title="Dhirwani AI Chat", page_icon="🤖", layout="wide")

if not API_KEY:
    st.error("GEMINI_API_KEY not found. Create a `.env` file with your key.")
    st.stop()

# --- Session state init ---
if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = None
if "search_results" not in st.session_state:
    st.session_state.search_results = None

# --- Sidebar ---
with st.sidebar:
    st.title("Dhirwani AI")

    # New Chat button
    if st.button("+ New Chat", use_container_width=True, type="primary"):
        st.session_state.current_chat_id = None
        st.session_state.search_results = None
        st.rerun()

    st.divider()

    # AI Search
    search_query = st.text_input("Search conversations...", placeholder="Search with AI")
    if search_query:
        results = search_messages(search_query, top_k=5)
        if results:
            st.caption(f"Found {len(results)} results")
            for r in results:
                score_pct = int(r["score"] * 100)
                label = r["content"][:60] + ("..." if len(r["content"]) > 60 else "")
                if st.button(f"[{score_pct}%] {label}", key=f"sr_{r['chat_id']}_{hash(r['content'])}"):
                    st.session_state.current_chat_id = r["chat_id"]
                    st.session_state.search_results = None
                    st.rerun()
        else:
            st.caption("No results found.")

    st.divider()

    # Memory viewer
    with st.expander("Memories", expanded=False):
        memories = get_active_memories()
        if memories:
            for m in memories:
                st.text(f"- {m['content']}")
        else:
            st.caption("No memories yet. Chat more to build context!")

    st.divider()

    # Chat history list
    st.caption("RECENT CHATS")
    chats = get_all_chats()
    for chat in chats:
        col1, col2 = st.columns([5, 1])
        with col1:
            title = chat["title"]
            display = title[:30] + ("..." if len(title) > 30 else "")
            if st.button(display, key=f"chat_{chat['id']}", use_container_width=True):
                st.session_state.current_chat_id = chat["id"]
                st.session_state.search_results = None
                st.rerun()
        with col2:
            if st.button("🗑", key=f"del_{chat['id']}"):
                delete_chat(chat["id"])
                if st.session_state.current_chat_id == chat["id"]:
                    st.session_state.current_chat_id = None
                st.rerun()

# --- Main chat area ---
st.title("🤖 Dhirwani AI Chat")

# Load messages for current chat
if st.session_state.current_chat_id:
    db_messages = get_messages(st.session_state.current_chat_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in db_messages]
else:
    messages = []
    st.caption("Start a new conversation below.")

# Render existing messages
for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Handle new user input ---
if prompt := st.chat_input("Type your message..."):

    # Create a new chat if none is active
    if not st.session_state.current_chat_id:
        # Use first 50 chars of the message as title
        title = prompt[:50] + ("..." if len(prompt) > 50 else "")
        chat_id = create_chat(title)
        st.session_state.current_chat_id = chat_id
    else:
        chat_id = st.session_state.current_chat_id

    # Save & display user message
    msg_id = add_message(chat_id, "user", prompt)
    store_embedding(chat_id, msg_id, "user", prompt)

    with st.chat_message("user"):
        st.markdown(prompt)

    # Build full conversation history for Gemini
    all_msgs = get_messages(chat_id)
    gemini_history = []

    # Inject cross-chat memory as system context
    system_context = build_system_context()
    if system_context:
        gemini_history.append({"role": "user", "parts": [{"text": system_context}]})
        gemini_history.append({"role": "model", "parts": [{"text": "Understood. I will use these memories naturally in our conversation."}]})

    for m in all_msgs:
        role = "user" if m["role"] == "user" else "model"
        gemini_history.append({"role": role, "parts": [{"text": m["content"]}]})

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
            except requests.exceptions.HTTPError:
                reply = f"API Error {resp.status_code}: {resp.text}"
            except Exception as e:
                reply = f"Error: {e}"

        st.markdown(reply)

    # Save assistant reply + embedding
    reply_msg_id = add_message(chat_id, "assistant", reply)
    store_embedding(chat_id, reply_msg_id, "assistant", reply)

    # Extract memories every 5 messages
    if should_extract_memories(chat_id):
        extract_and_save_memories(chat_id)

    st.rerun()
