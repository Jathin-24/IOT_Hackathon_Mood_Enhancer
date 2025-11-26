import os
import time
import json
import paho.mqtt.client as mqtt
from supabase import create_client
from collections import deque, Counter
import webbrowser
import subprocess
from config import SUPABASE_URL, SUPABASE_KEY


supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------- MQTT ----------------
broker = "broker.hivemq.com"
port = 1883
topic = "room/control"
client = mqtt.Client(protocol=mqtt.MQTTv311)
client.connect(broker, port, 60)

# ---------------- Emotion Smoothing ----------------
emotion_window = deque(maxlen=10)

def smooth_emotion():
    if not emotion_window:
        return None
    counts = Counter(emotion_window)
    if counts.get("Neutral", 0) / len(emotion_window) > 0.6 and len(counts) > 1:
        del counts["Neutral"]
    return counts.most_common(1)[0][0]

# ---------------- Fetch User Profile ----------------
def get_user_profile(user_id):
    """Fetch complete user knowledge from DB."""
    profile = {}

    # Basic info
    user_resp = supabase.table("users").select("*").eq("user_id", user_id).execute()
    profile['basic'] = user_resp.data[0] if user_resp.data else {}

    # Personality traits
    trait_resp = supabase.table("personality_traits").select("*").eq("user_id", user_id).execute()
    profile['personality'] = trait_resp.data[0] if trait_resp.data else {}

    # Preferences
    pref_resp = supabase.table("preferences").select("*").eq("user_id", user_id).execute()
    profile['preferences'] = pref_resp.data[0] if pref_resp.data else {}

    # Emotional mapping
    mood_resp = supabase.table("emotional_mapping").select("*").eq("user_id", user_id).execute()
    profile['emotional_mapping'] = mood_resp.data if mood_resp.data else []

    return profile

# ---------------- Decide Actions ----------------
def decide_action(smoothed_emotion, user_profile):
    """Decide actions based on emotion and user preferences."""
    action = {"light": "neutral", "music": None, "temperature": None}

    # Try to get user-specific mapping
    mapping = next((m for m in user_profile.get('emotional_mapping', []) if m['mood'].lower() == smoothed_emotion.lower()), None)

    if mapping:
        action["light"] = mapping.get("lighting_action", "neutral")
        action["music"] = mapping.get("music_action")
        action["temperature"] = mapping.get("temperature_action")
    else:
        # Default fallback
        if smoothed_emotion.lower() == "happy":
            action.update({"light": "bright", "music": "https://www.youtube.com/watch?v=3GwjfUFyY6M", "temperature": 24})
        elif smoothed_emotion.lower() == "sad":
            action.update({"light": "dim", "music": "https://www.youtube.com/watch?v=2Vv-BfVoq4g", "temperature": 26})
        elif smoothed_emotion.lower() == "angry":
            action.update({"light": "bright", "music": "https://www.youtube.com/watch?v=JGwWNGJdvx8", "temperature": 25})

    return action

# ---------------- Paths to Scripts ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHATBOT_SCRIPT = os.path.join(BASE_DIR, "chatbot.py")
MQTT = os.path.join(BASE_DIR, "mqtt.py")
EEG = os.path.join(BASE_DIR, "graph.py")
FINAL_EMOTION_SCRIPT = os.path.join(BASE_DIR, "final_emotion", "final_emotion.py")
WEBCAM_SCRIPT = os.path.join(BASE_DIR, "mood_webcam", "emotion_detect.py")
VOICE_SCRIPT = os.path.join(BASE_DIR, "voice_emotion", "voice_emotion.py")

# Ready flags
FINAL_FLAG = os.path.join(BASE_DIR, "final_emotion", "final_emotion_ready.flag")
WEBCAM_FLAG = os.path.join(BASE_DIR, "mood_webcam", "emotion_detect_ready.flag")
VOICE_FLAG = os.path.join(BASE_DIR, "voice_emotion", "voice_emotion_ready.flag")


def wait_for_ready_flags():
    print("⏳ Waiting for all scripts to be ready...")
    while not (os.path.exists(FINAL_FLAG) and os.path.exists(WEBCAM_FLAG) and os.path.exists(VOICE_FLAG)):
        time.sleep(0.5)
    print("✅ All scripts are ready!")

subprocess.run(["python", WEBCAM_SCRIPT], cwd=os.path.dirname(WEBCAM_SCRIPT))
# time.sleep(40)
subprocess.run(["python", VOICE_SCRIPT], cwd=os.path.dirname(VOICE_SCRIPT)) 
# time.sleep(40)
subprocess.run(["python", FINAL_EMOTION_SCRIPT], cwd=os.path.dirname(FINAL_EMOTION_SCRIPT))

# subprocess.run(["python", MQTT],)

    
#  Now you can safely run chatbot.py whenever needed
def run_chatbot(payload):
    subprocess.Popen(["python", CHATBOT_SCRIPT, json.dumps(payload)])

# ---------------- Main Loop ----------------
last_final_id = None
USER_ID = "8a0fe9e7-eaa7-4644-b955-231f1ed05071"  # replace with the user to monitor

                
while True:
    resp = supabase.table("final_emotion").select("*").order("id", desc=True).limit(1).execute()
    if resp.data:
        row = resp.data[0]
        final_id = row["id"]
        emotion = row["emotion"]

        if final_id != last_final_id:
            # Add to smoothing window
            emotion_window.append(emotion)
            smoothed = smooth_emotion()

            if smoothed:
                # Fetch user knowledge
                user_profile = get_user_profile(USER_ID)

                # Decide actions for ESP32
                action = decide_action(smoothed, user_profile)
                client.publish(topic, json.dumps(action))
                print(f"✅ Smoothed Emotion: {smoothed}")
                print(f"📡 Sent Action to ESP32: {action}")

                # Play music locally
                if action["music"]:
                    # webbrowser.open(action["music"])
                    pass

                # Send data to chatbot.py
                chatbot_payload = {
                    "mood": smoothed,
                    "action": action,
                    "user_profile": user_profile
                }
                # Wait for all ready flags
                wait_for_ready_flags()
                run_chatbot(chatbot_payload)                        

            last_final_id = final_id

    time.sleep(2)