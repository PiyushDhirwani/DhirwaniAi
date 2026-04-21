# Dhirwani AI Chat

A simple chat application powered by Google Gemini, built with Streamlit.

## Prerequisites

- Python 3.9+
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

3. **Add your API key**

   Create a `.env` file in the project root:

   ```bash
   echo 'GEMINI_API_KEY=your_api_key_here' > .env
   ```

   Replace `your_api_key_here` with your actual Gemini API key.

4. **Run the app**

   ```bash
   streamlit run app.py
   ```

   The app will open at [http://localhost:8501](http://localhost:8501).

## Tech Stack

- **Frontend/UI:** Streamlit
- **LLM:** Google Gemini (via REST API)
- **Model:** gemini-flash-latest
