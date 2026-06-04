from flask import Flask, render_template, request, jsonify, session
from groq import Groq
from dotenv import load_dotenv
import os
import uuid
from datetime import datetime

load_dotenv()  # .env file load aagum

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "839f0b3a2d7c54e929d880a7f0125f9d083a11141275a198bf987173f1f611e8")

# Groq Client
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
# Conversation history store (per session)
conversations = {}

SYSTEM_PROMPT = """You are a helpful AI assistant. 
Answer all questions clearly and helpfully.
If the user speaks Tamil, respond in Tamil.
If the user speaks English, respond in English.
Be concise, accurate, and friendly."""


@app.route("/")
def index():
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400

    session_id = session.get("session_id", str(uuid.uuid4()))

    # Init history for this session
    if session_id not in conversations:
        conversations[session_id] = []

    # Add user message
    conversations[session_id].append({
        "role": "user",
        "content": user_message
    })

    # Keep last 20 messages only
    history = conversations[session_id][-20:]

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",   # Free & powerful model
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                *history
            ],
            max_tokens=1024,
            temperature=0.7,
        )

        assistant_message = response.choices[0].message.content

        # Save to history
        conversations[session_id].append({
            "role": "assistant",
            "content": assistant_message
        })

        return jsonify({
            "response": assistant_message,
            "timestamp": datetime.now().strftime("%I:%M %p"),
            "model": response.model,
            "tokens": response.usage.total_tokens
        })

    except Exception as e:
        error_msg = str(e)
        if "api_key" in error_msg.lower() or "auth" in error_msg.lower():
            return jsonify({"error": "Invalid GROQ API Key! Check your .env file."}), 401
        elif "rate" in error_msg.lower():
            return jsonify({"error": "Rate limit exceeded. Wait a moment and try again."}), 429
        else:
            return jsonify({"error": f"Error: {error_msg}"}), 500


@app.route("/clear", methods=["POST"])
def clear():
    session_id = session.get("session_id")
    if session_id and session_id in conversations:
        conversations[session_id] = []
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    print("=" * 40)
    print("  Chatbot running at http://localhost:5000")
    print("=" * 40)
    app.run(debug=True, host="0.0.0.0", port=5000)