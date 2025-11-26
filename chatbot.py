# rahul_full_smart_room_ai_openai.py

from gtts import gTTS
from playsound import playsound
import speech_recognition as sr
import os
import time
import uuid
import webbrowser
from main import OpenAI
from config import OPENAI_KEY

# ---------------- OpenAI Setup ----------------
openai_client = OpenAI(api_key=OPENAI_KEY)

# --- Preferences ---
lighting_preferences = {'relax': 'warm_dim', 'sleep': 'off', 'study': 'bright_white'}
temperature_preferences = {'work': 24, 'relax': 23, 'sleep': 22}
music_preferences = {
    'sad': 'https://www.youtube.com/watch?v=1R5RjvZ0Ygk',
    'happy': 'https://www.youtube.com/watch?v=JGwWNGJdvx8',
    'relax': 'https://www.youtube.com/watch?v=JGwWNGJdvx8',
    'coding': 'https://www.youtube.com/watch?v=JGwWNGJdvx8'
}

# --- TTS ---
def speak(text):
    filename = f"temp_audio_{uuid.uuid4()}.mp3"
    tts = gTTS(text=text, lang='en')
    tts.save(filename)
    playsound(filename)
    os.remove(filename)
    time.sleep(0.3)

# --- Conversation ---
conversation = {
    "start": {
        "prompt": "Hey Rahul, I can sense that you're feeling angry right now. Want to talk about what's bothering you, or should we try some calming focus music first?",
        "responses": {"music": "I got you. Let's play some lofi beats to help you cool down."}
    },
    "music": {
        "prompt": "Music's on! Feeling a bit calmer already? You can tell me if you want to chat, keep relaxing, or focus on coding.",
        "responses": {
            "chat": "Sure! Let’s just hang out and talk about tech, AI, or anything interesting. What caught your eye in coding recently?",
            "relax": "Alright, Rahul. Let’s dim the lights to warm_dim and just enjoy the music for a bit.",
            "coding": "Awesome! Starting your lofi beats coding session. Want to work on a project or just explore new ideas?"
        }
    },
    "chat": {
        "prompt": "Cool! I love discussing tech. Have you seen any new AI tools or projects lately that excite you?",
        "responses": {
            "yes": "Nice! AI is evolving so fast. Which one impressed you the most and why?",
            "no": "No worries. We can brainstorm some fun small projects together to get inspired!"
        }
    },
    "yes": {
        "prompt": "That sounds exciting! Are you thinking about experimenting with it yourself or just exploring it for now?",
        "responses": {
            "experiment": "Amazing! Hands-on practice is the best way to learn. Do you want me to suggest a small project to try it out?",
            "exploring": "Cool! Sometimes just observing how AI works can spark ideas. Do you want to discuss its potential applications?"
        }
    },
    "experiment": {
        "prompt": "I have a small project idea you can start with. Do you want it to be coding-focused or AI-focused?",
        "responses": {
            "coding": "Perfect! Let’s build a mini algorithm project that can help you understand the concepts better.",
            "AI": "Great! How about a small AI chatbot or recommendation system to play around with?"
        }
    },
    "AI": {
        "prompt": "Awesome choice, Rahul! Starting a small AI project is always exciting. Do you want me to suggest next steps or just explore freely?",
        "responses": {
            "suggest": "Okay! First, outline the goal of your AI project, gather the necessary dataset, and then start with a simple prototype. Step by step, you’ll get it working smoothly!",
            "explore": "Sure! Go ahead and tinker with ideas, experiment, and see what works best. Learning through exploration is super fun!"
        }
    },
    "end": {
        "prompt": "Rahul, it looks like you’ve got a good plan now. Remember, it’s okay to take breaks and enjoy the process. I’m really proud of how you handled your mood and channelled it into something productive. Catch you later!",
        "responses": {}
    }
}

expected_responses = {
    "start": ["music"],
    "music": ["chat", "relax", "coding"],
    "chat": ["yes", "no"],
    "yes": ["experiment", "exploring"],
    "experiment": ["coding", "AI"],
    "AI": ["suggest", "explore"]
}

# --- Voice listening ---
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.adjust_for_ambient_noise(source, duration=0.5)
        audio = r.listen(source, timeout=5, phrase_time_limit=5)
        try:
            text = r.recognize_google(audio)
            print("me:", text)
            return text.lower()
        except sr.UnknownValueError:
            speak("Sorry, I didn't catch that. Can you repeat?")
            return listen()
        except sr.RequestError:
            speak("Speech recognition service error. Please check your connection.")
            return listen()

def match_input(user_input, keywords):
    for kw in keywords:
        if kw in user_input:
            return kw
    return None

# --- Smart room actions ---
def set_music(node):
    if node == "music":
        url = music_preferences['relax']
        speak("Playing your focus music, Rahul!")
        webbrowser.open(url)

def set_lighting(mode):
    light = lighting_preferences.get(mode, 'warm_dim')
    print(f"[Smart Room] Setting lights to: {light}")
    speak(f"Adjusting lights to {light}")

def set_temperature(mode):
    temp = temperature_preferences.get(mode, 23)
    print(f"[Smart Room] Setting temperature to: {temp}°C")
    speak(f"Setting room temperature to {temp} degrees Celsius")

# --- OpenAI greeting for start node ---
def get_openai_greeting(mood, user_profile):
    prompt = f"""
You are a personal assistant AI. The user is feeling {mood}.
User profile: {user_profile}
Respond empathetically and give a friendly greeting to start the conversation.
"""
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        print("OpenAI fallback:", e)
        return conversation["start"]["prompt"]

# --- Main conversation loop ---
def run_conversation(user_profile={}, mood="angry"):
    # Replace start prompt with OpenAI greeting
    conversation["start"]["prompt"] = get_openai_greeting(mood, user_profile)
    current_node = "start"

    while True:
        speak(conversation[current_node]["prompt"])
        print("AI:", conversation[current_node]["prompt"])

        if current_node == "music":
            set_music(current_node)
            set_lighting('relax')
            set_temperature('relax')

        if current_node == "end":
            break

        user_input = listen()

        if current_node in expected_responses:
            keywords = expected_responses[current_node]
            matched = match_input(user_input, keywords)
            if matched:
                if matched in conversation[current_node]["responses"]:
                    speak(conversation[current_node]["responses"][matched])
                    print("AI:", conversation[current_node]["responses"][matched])
                current_node = matched
            else:
                speak(f"I hear you, Rahul. Can you choose one of these: {', '.join(keywords)}?")
                print(f"AI: I hear you, Rahul. Choose one of these: {', '.join(keywords)}")
        else:
            current_node = "end"

if __name__ == "__main__":
    user_profile = {
        "basic": {"name": "Rahul Sharma", "age": 22, "gender": "Male", "occupation": "Computer Science Student", "location": "Bangalore", "languages": ["English","Hindi","Kannada"]},
        "personality": {"personality": "Friendly, curious, tech-enthusiastic", "stress_behavior": "needs motivational talk", "sad_behavior": "needs comforting chat", "happy_behavior": "enjoys lively conversation", "tired_behavior": "needs calm chat"},
        "preferences": {"lighting": lighting_preferences, "temperature": temperature_preferences, "music": music_preferences, "conversation_style": "casual, supportive, motivating"}
    }
    run_conversation(user_profile=user_profile, mood="angry")
