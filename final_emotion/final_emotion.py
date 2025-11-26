import time
from supabase import create_client, Client

# Supabase credentials
SUPABASE_URL = "https://bswkkhqpymcxliifoqhs.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJzd2traHFweW1jeGxpaWZvcWhzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg3MzM0MTAsImV4cCI6MjA3NDMwOTQxMH0.Iwi4BkMjO49iXslKxIDLHJxamrJGU3vrAPjpZSmZ-2M"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
count = 0

# ---------------- Fusion Logic ----------------
def fuse_emotions(face_emotion, face_conf, voice_emotion, voice_conf):
    # Weighted confidence approach
    weights = {"face": 0.6, "voice": 0.4}  # you can tune this
    scores = {}

    # Add face score
    scores[face_emotion] = face_conf * weights["face"]

    # Add voice score
    if voice_emotion in scores:
        scores[voice_emotion] += voice_conf * weights["voice"]
    else:
        scores[voice_emotion] = voice_conf * weights["voice"]

    # Pick emotion with max combined score
    final_emotion = max(scores, key=scores.get)
    confidence = scores[final_emotion]
    return final_emotion, confidence

# ---------------- Push Final Emotion ----------------
def push_final_emotion(emotion, confidence):
    data = {"emotion": emotion, "confidence": float(confidence)}
    supabase.table("final_emotion").insert(data).execute()
    print(f"✅ Pushed final emotion: {emotion} ({confidence:.2f})")
    

# ---------------- Main Loop ----------------
last_face_id = None
last_voice_id = None

while True:
    count = count + 1
    # print(count)
    # Get latest face emotion
    face_resp = supabase.table("emotions").select("*").order("id", desc=True).limit(1).execute()
    if face_resp.data:
        face_row = face_resp.data[0]
        face_emotion = face_row["emotion"]
        face_conf = float(face_row["confidence"])
        face_id = face_row["id"]
    else:
        face_emotion, face_conf, face_id = None, 0, None

    # Get latest voice emotion
    voice_resp = supabase.table("voice_emotion").select("*").order("id", desc=True).limit(1).execute()
    if voice_resp.data:
        voice_row = voice_resp.data[0]
        voice_emotion = voice_row["emotion"]
        voice_conf = float(voice_row["confidence"])
        voice_id = voice_row["id"]
    else:
        voice_emotion, voice_conf, voice_id = None, 0, None

    # Only fuse if there is new data
    if (face_id != last_face_id) or (voice_id != last_voice_id):
        if face_emotion and voice_emotion:
            final_emotion, confidence = fuse_emotions(face_emotion, face_conf, voice_emotion, voice_conf)
        elif face_emotion:
            final_emotion, confidence = face_emotion, face_conf
        elif voice_emotion:
            final_emotion, confidence = voice_emotion, voice_conf
        else:
            final_emotion, confidence = None, 0

        if final_emotion:
            push_final_emotion(final_emotion, confidence)
        
            last_face_id = face_id
            last_voice_id = voice_id
            
    if count > 5 :            
              # At the end of initialization, before main loop
        with open("final_emotion_ready.flag", "w") as f:
            f.write("ready")
                    
        break

    time.sleep(2)  # adjust polling interval
