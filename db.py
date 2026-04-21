import os
import uuid
from datetime import datetime

import mysql.connector
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# --- MySQL Connection ---
def get_mysql_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "dhirwani_ai"),
    )


# --- MongoDB Connection ---
def get_mongo_collection():
    client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = client["dhirwani_ai"]
    return db["message_embeddings"]


# --- Chat Operations ---
def create_chat(title="New Chat"):
    chat_id = str(uuid.uuid4())
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chats (id, title) VALUES (%s, %s)", (chat_id, title))
    conn.commit()
    cursor.close()
    conn.close()
    return chat_id


def get_all_chats():
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, title, updated_at FROM chats ORDER BY updated_at DESC")
    chats = cursor.fetchall()
    cursor.close()
    conn.close()
    return chats


def update_chat_title(chat_id, title):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE chats SET title = %s WHERE id = %s", (title, chat_id))
    conn.commit()
    cursor.close()
    conn.close()


def delete_chat(chat_id):
    # Delete embeddings from MongoDB
    collection = get_mongo_collection()
    collection.delete_many({"chat_id": chat_id})
    # Delete chat and messages from MySQL (cascade)
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chats WHERE id = %s", (chat_id,))
    conn.commit()
    cursor.close()
    conn.close()


# --- Message Operations ---
def add_message(chat_id, role, content):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (chat_id, role, content) VALUES (%s, %s, %s)",
        (chat_id, role, content),
    )
    msg_id = cursor.lastrowid
    # Touch the chat's updated_at
    cursor.execute("UPDATE chats SET updated_at = NOW() WHERE id = %s", (chat_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return msg_id


def get_messages(chat_id):
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT role, content, created_at FROM messages WHERE chat_id = %s ORDER BY created_at ASC",
        (chat_id,),
    )
    messages = cursor.fetchall()
    cursor.close()
    conn.close()
    return messages


def get_message_count(chat_id):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM messages WHERE chat_id = %s", (chat_id,))
    count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return count


# --- Memory Operations ---
def save_memory(content, source_chat_id=None, memory_type="fact"):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO memories (content, source_chat_id, memory_type) VALUES (%s, %s, %s)",
        (content, source_chat_id, memory_type),
    )
    conn.commit()
    cursor.close()
    conn.close()


def get_active_memories():
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, content, memory_type, updated_at FROM memories WHERE is_active = TRUE ORDER BY updated_at DESC"
    )
    memories = cursor.fetchall()
    cursor.close()
    conn.close()
    return memories


def update_memory(memory_id, content):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE memories SET content = %s WHERE id = %s", (content, memory_id)
    )
    conn.commit()
    cursor.close()
    conn.close()


def deactivate_memory(memory_id):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE memories SET is_active = FALSE WHERE id = %s", (memory_id,))
    conn.commit()
    cursor.close()
    conn.close()
