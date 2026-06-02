import os
from flask import Flask, request, Response
from dotenv import load_dotenv
from db import init_db
import ussd_handler

load_dotenv()

app = Flask(__name__)


@app.route("/ussd", methods=["POST"])
def ussd_callback():
    """
    Africa's Talking POSTs these fields:
      sessionId   - unique session identifier
      serviceCode - the USSD code dialed
      phoneNumber - caller's phone number
      text        - cumulative input, '*' separated
    """
    session_id   = request.values.get("sessionId", "")
    phone_number = request.values.get("phoneNumber", "")
    text         = request.values.get("text", "")

    print(f"[USSD] session={session_id} phone={phone_number} text='{text}'")

    response_text = ussd_handler.handle(session_id, phone_number, text)

    return Response(response_text, content_type="text/plain")


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "service": "Mama Lishe Tracker"}, 200


if __name__ == "__main__":
    init_db()
    print("✅ Database initialized")
    print("🚀 Starting Mama Lishe Tracker...")
    app.run(debug=True, port=5000)
