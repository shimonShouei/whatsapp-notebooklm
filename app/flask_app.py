import asyncio
import traceback
from flask import Flask, request, jsonify

from app.config import FLASK_PORT
from app.parser import parse_whatsapp_chat
from app.notebooklm_service import generate_audio_overview

app = Flask(__name__)


@app.route("/generate", methods=["POST"])
def generate():
    body = request.get_json(silent=True)
    if not body or not body.get("text", "").strip():
        return jsonify({"error": "Missing or empty 'text' field"}), 400

    raw_text = body["text"]

    parsed = parse_whatsapp_chat(raw_text)
    if not parsed.strip():
        parsed = raw_text.strip()

    try:
        audio_path = asyncio.run(generate_audio_overview(parsed))
        return jsonify({"audio_path": audio_path})
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Audio generation failed"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=FLASK_PORT)
