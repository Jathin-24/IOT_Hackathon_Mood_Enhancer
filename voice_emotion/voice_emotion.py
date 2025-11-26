import sounddevice as sd
import torch
from supabase import create_client, Client
import time
import numpy as np
from transformers import Wav2Vec2ForSequenceClassification, Wav2Vec2FeatureExtractor

# ------------------ Supabase credentials ------------------
SUPABASE_URL = "https://bswkkhqpymcxliifoqhs.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJzd2traHFweW1jeGxpaWZvcWhzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg3MzM0MTAsImV4cCI6MjA3NDMwOTQxMH0.Iwi4BkMjO49iXslKxIDLHJxamrJGU3vrAPjpZSmZ-2M"
count = 0

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def push_emotion_to_supabase(emotion, confidence=0.0):
    try:
        data = {"emotion": emotion, "confidence": float(confidence)}
        supabase.table("voice_emotion").insert(data).execute()
        print("✅ Pushed to Supabase")
    except Exception as e:
        print("⚠️ Failed to push to Supabase:", e)

# ------------------ Model Setup ------------------
device = torch.device("cpu")  # CPU only
model_name = "superb/wav2vec2-base-superb-er"

feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(model_name)
model = Wav2Vec2ForSequenceClassification.from_pretrained(model_name).to(device)
model.eval()

# Emotion classes
emotion_labels = ['angry', 'happy', 'neutral', 'sad']

# ------------------ Audio Recording ------------------
def record_audio(duration=5, fs=16000):
    """Record audio from microphone"""
    print("🎙️ Recording...")
    audio = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype="float32")
    sd.wait()
    return audio.squeeze()

# ------------------ Emotion Prediction ------------------
def predict_smoothed_emotion(audio, fs=16000, chunk_size=16000):
    """
    Split audio into chunks, average probabilities for stable prediction
    chunk_size=16000 samples = 1 second
    """
    # Normalize audio
    audio = audio / (np.max(np.abs(audio)) + 1e-9)
    
    probs_total = torch.zeros(len(emotion_labels))
    
    for start in range(0, len(audio), chunk_size):
        chunk = audio[start:start+chunk_size]
        if len(chunk) == 0:
            continue
        inputs = feature_extractor(chunk, sampling_rate=fs, return_tensors="pt")
        with torch.no_grad():
            logits = model(**{k: v.to(device) for k,v in inputs.items()}).logits
        probs_total += torch.softmax(logits, dim=-1).squeeze()
    
    probs_total /= probs_total.sum()  # normalize
    confidence, predicted_idx = torch.max(probs_total, dim=-1)
    
    return emotion_labels[predicted_idx.item()], confidence.item()

MAX = 2
# ------------------ Main Loop ------------------
while count < MAX:
    try:
        audio = record_audio(5)  # Record 5 seconds
        
        predicted_emotion, confidence = predict_smoothed_emotion(audio)
        
        print(f"Detected Emotion: {predicted_emotion} ({confidence:.2f})")
        push_emotion_to_supabase(predicted_emotion, confidence)
        
        count = count + 1
        time.sleep(1)
            
        
    except Exception as e:
        print("⚠️ Error:", e)
        time.sleep(1)

with open("voice_emotion_ready.flag", "w") as f:
    f.write("ready")