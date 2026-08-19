# 🐍 PyBuddy — Memory-Based Python Programming Chatbot for Beginners

PyBuddy is a lightweight web chatbot that helps absolute beginners learn
Python programming. It runs locally, talks to a locally-hosted **Ollama**
model (`llama3.2:latest`), remembers your conversation across the session
using **SQLite**, and grounds its answers with a small curated **knowledge
base** of beginner Python topics (`data.json`). The front end is built
entirely with **Bootstrap 5** — no custom CSS/JS beyond the minimal
JavaScript needed to call the backend API.

---

## ✨ Features

- 💬 **Floating chat icon** (bottom-right) that opens a chat window (Bootstrap offcanvas)
- 🧠 **Memory** — conversation history is stored per browser session in `db.sqlite` and reloaded on page refresh
- 📚 **Knowledge base grounding** — `data.json` supplies `description`, `type`, `recycle_details` (code reuse tips), `recommendations`, and `suggestions` for core beginner topics, injected into the model's context when relevant
- 🎨 **Bootstrap-only UI** — no hand-written CSS, all layout/styling/interaction (navbar, cards, offcanvas, buttons) uses Bootstrap classes and components
- 🤖 **Local LLM** — powered by [Ollama](https://ollama.com) running `llama3.2:latest`, no external API keys or costs

---

## 📁 Project Structure

```
session/
├── app.py                 # Flask backend (routes, SQLite memory, Ollama calls)
├── data.json               # Beginner Python knowledge base
├── db.sqlite                # Auto-created on first run — stores chat history
├── requirements.txt         # Python dependencies
└── templates/
    └── index.html            # Bootstrap-only front end + chat widget
```

---

## ✅ Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com/download) installed and running locally
- The `llama3.2:latest` model pulled

---

## 🚀 Setup & Run

**1. Clone / download the project and move into the `session` folder**
```bash
cd session
```

**2. Create a virtual environment (recommended)**
```bash
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
```

**3. Install Python dependencies**
```bash
pip install -r requirements.txt
```

**4. Pull the Ollama model** (only needed once)
```bash
ollama pull llama3.2:latest
```

**5. Make sure Ollama is running**
```bash
ollama serve
```
> On macOS/Windows, Ollama usually runs automatically in the background after installation — you can skip this if it's already running.

**6. Run the Flask app**
```bash
python app.py
```

**7. Open the app in your browser**
```
http://localhost:5000
```

Click the round chat icon in the bottom-right corner to start chatting with PyBuddy.

---

## 🔌 API Endpoints

| Method | Route      | Description                                             |
|--------|------------|-----------------------------------------------------------|
| GET    | `/`        | Renders the main page (`index.html`)                      |
| GET    | `/history` | Returns the current session's stored chat history (JSON)  |
| POST   | `/chat`    | Accepts `{ "message": "..." }`, returns `{ "reply": "..." }` |
| POST   | `/clear`   | Clears the current session's chat history                 |

---

## 🧩 How Memory Works

- Each browser is assigned a unique `session_id` (via Flask's signed session cookie) on first visit.
- Every user/assistant message is saved to the `chat_history` table in `db.sqlite`, tagged with that `session_id`.
- On each new question, the last several turns for that session are pulled back out of SQLite and replayed to the model, so PyBuddy has continuity within a conversation.
- Refreshing the page reloads history from `/history` so the chat window isn't empty.
- Clicking **"Clear Conversation"** wipes that session's rows from `db.sqlite`.

---

## 📚 How the Knowledge Base Works

`data.json` contains an array of beginner Python topics (Variables, Data
Types, Conditionals, Loops, Functions, Lists, Strings, Modules). Each entry
has:

| Field             | Meaning                                                            |
|-------------------|----------------------------------------------------------------------|
| `topic`           | Name of the concept                                                  |
| `description`     | Plain-language explanation                                           |
| `type`            | Category (e.g. Basic Concept, Control Flow, Data Structure)          |
| `recycle_details` | How that concept helps you reuse/recycle code (functions, modules...) |
| `recommendations` | Best-practice tips for using it well                                  |
| `suggestions`     | A small practice exercise for the learner                             |

When you send a message, `app.py` does a simple keyword match against the
`topic` field of each entry. Matching entries are formatted and inserted
into the system prompt sent to Ollama, so answers can be grounded in this
reference material while still allowing the model to answer freely when
nothing matches.

---

## 🎨 Front-End Notes

- Built entirely with **Bootstrap 5** (CDN) + **Bootstrap Icons** — no custom stylesheet.
- The chat window is a Bootstrap **offcanvas** component, opened/closed via `data-bs-toggle` / `data-bs-dismiss` attributes (no custom JS required for that behavior).
- The only JavaScript in `index.html` handles `fetch()` calls to `/chat`, `/history`, and `/clear` — required because Bootstrap alone cannot talk to a backend API.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| "Could not reach the local Ollama server" | Run `ollama serve` and confirm `ollama list` shows `llama3.2:latest` |
| Chat window doesn't open | Ensure `bootstrap.bundle.min.js` loaded (check browser console / network access) |
| History doesn't persist | Confirm `db.sqlite` is writable and `app.secret_key` isn't changing between restarts |
| Slow first response | The first call to a newly loaded Ollama model can take longer while it loads into memory |

---

## 🔒 Notes on Production Use

This project is set up for **local development** (`debug=True`, a hardcoded
`secret_key`, SQLite). Before deploying anywhere public:
- Set `debug=False`
- Replace `app.secret_key` with a securely generated random value (e.g. from an environment variable)
- Consider a production-grade database if you expect concurrent users
- Add authentication if the chatbot should not be publicly accessible

---

## 📄 License

Free to use and modify for learning purposes.
