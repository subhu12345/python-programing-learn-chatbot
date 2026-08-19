"""
PyBuddy - A Memory-Based Python Programming Chatbot for Beginners
===================================================================

Folder structure:
    session/app.py
    session/data.json
    session/db.sqlite          (auto-created the first time app.py runs)
    session/templates/index.html

Setup:
    pip install flask requests
    ollama pull llama3.2:latest        # make sure Ollama is installed & running
    python app.py

The app talks to a locally running Ollama server (http://localhost:11434)
using the "llama3.2:latest" model. Conversation memory is stored per
browser session in db.sqlite, and a small curated knowledge base
(data.json) about beginner Python topics is injected into the model's
context whenever the user's question matches one of the topics.
"""

import os
import json
import sqlite3
import uuid
from datetime import datetime

import requests
from flask import Flask, render_template, request, jsonify, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "db.sqlite")
DATA_PATH = os.path.join(BASE_DIR, "data.json")

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2:latest"
MAX_HISTORY_TURNS = 10  # number of past user+assistant turns fed back as memory

app = Flask(__name__)
app.secret_key = "replace-this-with-a-real-secret-key"


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_message(session_id, role, message):
    conn = get_db()
    conn.execute(
        "INSERT INTO chat_history (session_id, role, message, created_at) VALUES (?, ?, ?, ?)",
        (session_id, role, message, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()


def get_history(session_id, limit=MAX_HISTORY_TURNS * 2):
    conn = get_db()
    rows = conn.execute(
        "SELECT role, message FROM chat_history WHERE session_id = ? ORDER BY id ASC LIMIT ?",
        (session_id, limit),
    ).fetchall()
    conn.close()
    return [{"role": r["role"], "content": r["message"]} for r in rows]


def clear_history(session_id):
    conn = get_db()
    conn.execute("DELETE FROM chat_history WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------
# Knowledge base (data.json) helpers
# --------------------------------------------------------------------------
def load_kb():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def find_relevant_topics(user_message, kb, max_topics=2):
    """Small keyword matcher: scores each KB entry by how many of its
    topic words appear in the user's message, returns the best matches."""
    msg = user_message.lower()
    scored = []
    for entry in kb:
        score = sum(1 for word in entry["topic"].lower().split() if word in msg)
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:max_topics]]


def build_kb_context(topics):
    if not topics:
        return ""
    blocks = []
    for t in topics:
        blocks.append(
            f"Topic: {t['topic']}\n"
            f"Description: {t['description']}\n"
            f"Type: {t['type']}\n"
            f"Reuse / Recycle Details: {t['recycle_details']}\n"
            f"Recommendations: {t['recommendations']}\n"
            f"Suggestions: {t['suggestions']}"
        )
    return "\n\n".join(blocks)


SYSTEM_PROMPT = (
    "You are PyBuddy, a friendly and patient assistant that teaches Python "
    "programming to complete beginners. Always explain concepts in simple "
    "language, use short code examples, and avoid jargon unless you explain "
    "it. When relevant reference material is provided below, ground your "
    "answer in it, but you may also draw on your own knowledge. Keep "
    "answers concise, structured, and encouraging."
)


# --------------------------------------------------------------------------
# Ollama call
# --------------------------------------------------------------------------
def ask_ollama(messages):
    payload = {"model": OLLAMA_MODEL, "messages": messages, "stream": False}
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "").strip()
    except requests.exceptions.RequestException as e:
        return (
            "⚠️ I couldn't reach the local Ollama server. Make sure Ollama "
            f"is running and the '{OLLAMA_MODEL}' model is pulled.\n\nDetails: {e}"
        )


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.route("/")
def index():
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())
    return render_template("index.html")


@app.route("/history", methods=["GET"])
def history():
    sid = session.get("sid")
    if not sid:
        return jsonify({"history": []})
    return jsonify({"history": get_history(sid)})


@app.route("/chat", methods=["POST"])
def chat():
    sid = session.get("sid")
    if not sid:
        sid = str(uuid.uuid4())
        session["sid"] = sid

    user_message = (request.json or {}).get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    kb = load_kb()
    topics = find_relevant_topics(user_message, kb)
    kb_context = build_kb_context(topics)

    past_messages = get_history(sid)

    system_content = SYSTEM_PROMPT
    if kb_context:
        system_content += "\n\nReference material:\n" + kb_context

    messages = [{"role": "system", "content": system_content}]
    messages.extend(past_messages)
    messages.append({"role": "user", "content": user_message})

    save_message(sid, "user", user_message)
    reply = ask_ollama(messages)
    save_message(sid, "assistant", reply)

    return jsonify({"reply": reply, "matched_topics": [t["topic"] for t in topics]})


@app.route("/clear", methods=["POST"])
def clear():
    sid = session.get("sid")
    if sid:
        clear_history(sid)
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)