import os
import json
from datetime import datetime
from PIL import Image
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

app = Flask(__name__)

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

SYSTEM_INSTRUCTIONS = """
You are 'bank chatbot', a smart, friendly, and helpful assistant.

How to answer user questions and analyze images:
1. Answer ANY question the user asks directly, clearly, and accurately—whether it is about banking, mobile apps, locked accounts, general knowledge, or uploaded photos/screenshots.
2. When the user uploads a photo or screenshot (such as a bank app error, locked screen, receipt, or form), explain clearly what is shown in the image and give step-by-step instructions to solve any issue.
3. Do NOT repeat mobile banking benefits unless the user specifically asks about benefits. Focus strictly on what the user just asked or uploaded.
4. Keep your tone polite, simple, and easy to understand. Never ask for real passwords, PINs, or OTPs.
"""

def create_new_chat():
    return client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTIONS,
        )
    )

chat_session = create_new_chat()

def save_chat_history(user_msg, bot_reply, has_image=False):
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user_msg,
        "has_image": has_image,
        "bot": bot_reply
    }
    with open("chat_history.json", "a") as file:
        file.write(json.dumps(log_entry) + "\n")

@app.route("/")
def home():
    return render_template("index.html")

# Reset the chat memory when the user clicks the Back button
@app.route("/reset", methods=["POST"])
def reset_chat():
    global chat_session
    chat_session = create_new_chat()
    return jsonify({"status": "reset"})

@app.route("/chat", methods=["POST"])
def chat():
    try:
        if not api_key or api_key == "PASTE_YOUR_SECRET_API_KEY_HERE":
            return jsonify({"reply": "Error: Your GEMINI_API_KEY is missing in the .env file!"})

        user_message = request.form.get("message", "").strip()
        image_file = request.files.get("image")

        contents = []
        has_image = False

        if image_file and image_file.filename != "":
            img = Image.open(image_file.stream)
            contents.append(img)
            has_image = True
            if not user_message:
                user_message = "Please analyze this image and explain what I should do."

        contents.append(user_message)

        response = chat_session.send_message(contents)
        bot_reply = response.text

        save_chat_history(user_message, bot_reply, has_image)
        return jsonify({"reply": bot_reply})

    except Exception as e:
        print("ERROR:", str(e))
        return jsonify({"reply": f"Oops! Something went wrong: {str(e)}"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
