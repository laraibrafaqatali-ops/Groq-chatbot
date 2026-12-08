import os

from flask import Flask, render_template, request, jsonify
from groq import Groq, NotFoundError
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Model names that are not chat models (audio, safety, etc.)
SKIP_WORDS = ("whisper", "tts", "guard", "orpheus", "embed", "playai", "safeguard")
# Preferred model families, in order
PREFER_WORDS = ("llama", "gpt-oss", "qwen", "kimi")

_cached_model = None


def pick_model(client):
    """Ask Groq which models are active and choose a chat model."""
    ids = [m.id for m in client.models.list().data]
    chat_ids = [i for i in ids if not any(w in i.lower() for w in SKIP_WORDS)]

    for word in PREFER_WORDS:
        for model_id in chat_ids:
            if word in model_id.lower():
                return model_id

    if chat_ids:
        return chat_ids[0]
    raise RuntimeError("No chat model available for this API key")


def generate_response(messages):
    global _cached_model

    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    model = _cached_model or os.environ.get("GROQ_MODEL")

    full_messages = [
        {"role": "system", "content": "You are a helpful AI assistant."},
        *messages,
    ]

    def ask(model_name):
        return client.chat.completions.create(
            model=model_name,
            messages=full_messages,
        )

    try:
        if not model:
            raise NotFoundError  # trigger auto-pick below
        completion = ask(model)
    except Exception as err:
        if model and not isinstance(err, NotFoundError):
            raise
        model = pick_model(client)
        app.logger.warning("Using model: %s (set GROQ_MODEL=%s in .env)", model, model)
        completion = ask(model)

    _cached_model = model
    return completion.choices[0].message.content


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    messages = data.get("messages")

    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "Messages are required"}), 400

    if len(messages) > 20:
        return jsonify({"error": "Too many messages"}), 400

    for message in messages:
        if (
            not isinstance(message, dict)
            or message.get("role") not in ("user", "assistant")
            or not isinstance(message.get("content"), str)
            or not message["content"].strip()
        ):
            return jsonify({"error": "Invalid message"}), 400

    try:
        answer = generate_response(messages)

        return jsonify({
            "response": answer
        })

    except Exception:
        app.logger.exception("Groq API error")

        return jsonify({
            "error": "Unable to generate response"
        }), 502


if __name__ == "__main__":
    app.run(debug=True)