import os

import numpy as np
import requests
from dotenv import load_dotenv

from db import get_mongo_collection

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
EMBED_URL = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"


def generate_embedding(text):
    """Generate an embedding vector for the given text using Gemini REST API."""
    resp = requests.post(
        EMBED_URL,
        headers={
            "Content-Type": "application/json",
            "X-goog-api-key": API_KEY,
        },
        json={
            "content": {"parts": [{"text": text}]},
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["embedding"]["values"]


def store_embedding(chat_id, message_id, role, content):
    """Generate and store embedding for a message in MongoDB."""
    try:
        vector = generate_embedding(content)
        collection = get_mongo_collection()
        collection.insert_one({
            "chat_id": chat_id,
            "message_id": message_id,
            "role": role,
            "content": content,
            "embedding": vector,
        })
    except Exception as e:
        print(f"Warning: Failed to store embedding: {e}")


def search_messages(query, top_k=10):
    """Search across all stored messages using cosine similarity."""
    try:
        query_vector = np.array(generate_embedding(query))
        collection = get_mongo_collection()

        # Fetch all embeddings from MongoDB
        docs = list(collection.find({}, {"chat_id": 1, "role": 1, "content": 1, "embedding": 1}))
        if not docs:
            return []

        # Compute cosine similarity
        results = []
        for doc in docs:
            doc_vector = np.array(doc["embedding"])
            similarity = np.dot(query_vector, doc_vector) / (
                np.linalg.norm(query_vector) * np.linalg.norm(doc_vector) + 1e-10
            )
            results.append({
                "chat_id": doc["chat_id"],
                "role": doc["role"],
                "content": doc["content"],
                "score": float(similarity),
            })

        # Sort by similarity and return top_k
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
    except Exception as e:
        print(f"Search error: {e}")
        return []
