# Dhirwani AI Chat

A ChatGPT-like application powered by Google Gemini with persistent chat history and AI-powered search.

## Features

- Chat with Google Gemini (REST API)
- Persistent chat history stored in MySQL
- Sidebar with all past conversations
- AI-powered semantic search across all conversations (embeddings stored in MongoDB)
- Delete old chats
- Auto-generated chat titles
- **Cross-chat memory** — AI extracts key facts every 5 messages, remembers them across conversations
- Memory viewer in sidebar

## Prerequisites

- Python 3.9+
- MySQL 8.0+
- MongoDB 6.0+
- A Google Gemini API key ([Get one here](https://aistudio.google.com/apikey))

## Setup

1. **Clone the repo**

   ```bash
   git clone https://github.com/PiyushDhirwani/DhirwaniAi.git
   cd DhirwaniAi
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Set up MySQL database**

   ```bash
   mysql -u root -p < schema.sql
   ```

4. **Make sure MongoDB is running**

   ```bash
   mongod
   ```

5. **Configure environment**

   Create a `.env` file in the project root:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your Gemini API key and database credentials.

6. **Run the app**

   ```bash
   streamlit run app.py --server.headless true
   ```

   The app will open at [http://localhost:8501](http://localhost:8501).

## How Memory Works

1. Every 5 messages in a chat, Gemini extracts key facts/preferences from the conversation
2. Facts are stored in the MySQL `memories` table
3. When you start any new chat, all active memories are injected as context
4. Memories are automatically deduplicated and merged over time
5. View current memories via the "Memories" expander in the sidebar

## Project Structure

```
app.py            # Main Streamlit app (UI + chat logic)
db.py             # MySQL + MongoDB database operations
memory.py         # Memory extraction, merging, and injection
embeddings.py     # Gemini embedding generation + semantic search
schema.sql        # MySQL schema (chats, messages, memories)
requirements.txt  # Python dependencies
.env.example      # Environment variable template
```

## Tech Stack

- **Frontend/UI:** Streamlit
- **LLM:** Google Gemini (via REST API)
- **Model:** gemini-flash-latest
- **Chat Storage:** MySQL
- **Memory System:** MySQL + Gemini (fact extraction)
- **Embeddings:** MongoDB + Gemini text-embedding-004
