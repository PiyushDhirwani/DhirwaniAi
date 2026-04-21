import os

import requests
from dotenv import load_dotenv

from db import get_active_memories, get_messages, get_message_count, save_memory

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-flash-latest"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

EXTRACT_PROMPT = """You are a memory extraction system. Analyze the following conversation and extract key facts, user preferences, and important context that should be remembered for future conversations.

Rules:
- Return ONLY a bullet list of distinct facts/preferences, one per line
- Each line should start with "- "
- Be concise — each fact should be one short sentence
- Focus on: user preferences, personal info, technical choices, project details, recurring topics
- If no new memorable facts exist, return exactly: NONE

Conversation:
{conversation}"""

MEMORY_UPDATE_PROMPT = """You are a memory management system. You have existing memories and new facts extracted from a recent conversation.

Existing memories:
{existing_memories}

New facts from latest conversation:
{new_facts}

Rules:
- Merge new facts with existing memories
- Remove duplicates — keep the most recent/accurate version
- Return ONLY a bullet list of all memories to keep, one per line, starting with "- "
- Be concise — each memory should be one short sentence
- If nothing changed, return the existing memories as-is"""

# How often to extract memories (every N messages)
MEMORY_INTERVAL = 5


def _call_gemini(prompt):
    """Make a Gemini API call and return the text response."""
    resp = requests.post(
        API_URL,
        headers={
            "Content-Type": "application/json",
            "X-goog-api-key": API_KEY,
        },
        json={
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def build_system_context():
    """Build a system context string from all active memories."""
    memories = get_active_memories()
    if not memories:
        return None

    memory_lines = [m["content"] for m in memories]
    context = (
        "You are Dhirwani AI, a helpful assistant. "
        "Here are things you remember about the user from previous conversations:\n"
        + "\n".join(f"- {line}" for line in memory_lines)
        + "\n\nUse these memories naturally in conversation when relevant. "
        "Do not explicitly mention that you have a memory system."
    )
    return context


def should_extract_memories(chat_id):
    """Check if we should extract memories (every MEMORY_INTERVAL messages)."""
    count = get_message_count(chat_id)
    return count > 0 and count % MEMORY_INTERVAL == 0


def extract_and_save_memories(chat_id):
    """Extract memories from conversation and save to database."""
    try:
        messages = get_messages(chat_id)
        if not messages:
            return

        # Format conversation for the extraction prompt
        convo_text = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in messages
        )
        prompt = EXTRACT_PROMPT.format(conversation=convo_text)
        result = _call_gemini(prompt)

        if result.strip() == "NONE":
            return

        # Parse extracted facts
        new_facts = [
            line.lstrip("- ").strip()
            for line in result.strip().split("\n")
            if line.strip().startswith("- ")
        ]

        if not new_facts:
            return

        # Get existing memories for dedup/merge
        existing = get_active_memories()
        if existing:
            existing_text = "\n".join(f"- {m['content']}" for m in existing)
            new_facts_text = "\n".join(f"- {f}" for f in new_facts)
            merge_prompt = MEMORY_UPDATE_PROMPT.format(
                existing_memories=existing_text, new_facts=new_facts_text
            )
            merged = _call_gemini(merge_prompt)
            merged_facts = [
                line.lstrip("- ").strip()
                for line in merged.strip().split("\n")
                if line.strip().startswith("- ")
            ]

            if merged_facts:
                # Deactivate old memories and save merged set
                from db import deactivate_memory
                for m in existing:
                    deactivate_memory(m["id"])
                for fact in merged_facts:
                    save_memory(fact, source_chat_id=chat_id, memory_type="fact")
        else:
            # No existing memories — just save new ones
            for fact in new_facts:
                save_memory(fact, source_chat_id=chat_id, memory_type="fact")

    except Exception as e:
        print(f"Memory extraction error: {e}")
