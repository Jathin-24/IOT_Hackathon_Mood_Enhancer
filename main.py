# File: gemini_chat_cli.py

import google.generativeai as genai
import os

# =============== CONFIGURATION ===============
API_KEY = "AIzaSyCM61rasK62kde8QpMyM7lpVG8rkDvT5xE"  # Set as env variable or replace with your key


genai.configure(api_key=API_KEY)

# =============== INITIALIZE MODEL ===============
model = genai.GenerativeModel('gemini-pro')
chat = model.start_chat(history=[])

# =============== CHAT LOOP ===============
print("\n🧠 Gemini CLI Chatbot (type 'exit' to quit)\n")

while True:
    user_input = input("You: ")
    if user_input.lower() in ["exit", "quit"]:
        print("👋 Goodbye!")
        break

    try:
        response = chat.send_message(user_input)
        print("Gemini:", response.text)
    except Exception as e:
        print("⚠️ Error:", e)
