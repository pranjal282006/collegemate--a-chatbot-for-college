# CollegeMate Chatbot (Demo)

A small Flask + static frontend demo that simulates a college assistant bot.

Requirements

- Python 3.8+
- Install dependencies:

```powershell
pip install -r requirements.txt
```

Run

```powershell
python .\app.py
```

Open http://127.0.0.1:5000/ in your browser. The page will show a "Server not reachable" banner if the backend isn't running (it pings `/health`).

Notes

- Replies are based on `data/knowledge_base.json`. You can ask about courses, fees (e.g. "B.Tech fees"), scholarships, admissions, documents, and contact info.
- The frontend will disable the message input when the backend is offline.

OpenAI integration

For friendlier, more natural answers (and better handling of varied wording like "Btech fee"), set your OpenAI API key:

- **Option A:** Create a `.env` file in the project root (copy from `.env.example`) and add:
  `OPENAI_API_KEY=your-key-here`
- **Option B:** Set the environment variable before running. In PowerShell:
  `$env:OPENAI_API_KEY = "sk-..."; python .\app.py`

The server will use OpenAI when the key is present. Do not commit `.env` or your API key to source control.
