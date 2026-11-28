import os
import requests
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-3.8-flash:generateContent"
)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/ask", methods=["POST"])
def ask():
    if not GEMINI_API_KEY:
        return jsonify({"error": "GEMINI_API_KEY አልተዋቀረም።"}), 500

    data = request.get_json(silent=True) or {}
    topic = (data.get("topic") or "").strip()
    question = (data.get("question") or "").strip()

    if not question:
        return jsonify({"error": "እባክዎ ጥያቄዎን ያስገቡ።"}), 400

    prompt = f"ርዕስ: {topic}\nጥያቄ: {question}" if topic else question
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        resp = requests.post(
            f"{GEMINI_URL}?key={GEMINI_API_KEY}",
            json=payload,
            timeout=90,
        )
        body = resp.json()

        if resp.status_code != 200:
            msg = body.get("error", {}).get("message") or f"API ስህተት ({resp.status_code})"
            return jsonify({"error": msg}), resp.status_code

        candidates = body.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        answer = "".join(p.get("text", "") for p in parts).strip()

        if not answer:
            return jsonify({"error": "መልስ አልተመለሰም።"}), 502

        return jsonify({"answer": answer}), 200

    except requests.Timeout:
        return jsonify({"error": "ጊዜው አልፎበታል (Timeout)። እንደገና ይሞክሩ።"}), 504
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
