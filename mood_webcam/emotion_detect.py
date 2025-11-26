import cv2
import os
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
from supabase import create_client, Client
from collections import deque

# ---------------- Supabase Setup ----------------

# Supabase credentials
SUPABASE_URL = "https://bswkkhqpymcxliifoqhs.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJzd2traHFweW1jeGxpaWZvcWhzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg3MzM0MTAsImV4cCI6MjA3NDMwOTQxMH0.Iwi4BkMjO49iXslKxIDLHJxamrJGU3vrAPjpZSmZ-2M"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def push_emotion_to_supabase(emotion, confidence=0.0):
    data = {
        "emotion": emotion,
        "confidence": float(confidence)
    }
    supabase.table("emotions").insert(data).execute()

# ---------------- Emotion Model Setup ----------------
model_best = load_model('face_model.h5')  # Path to your model
class_names = ['Angry', 'Disgusted', 'Fear', 'Happy', 'Sad', 'Surprise', 'Neutral']

# Haar cascade for face detection
cascade_path = os.path.join(os.path.dirname(__file__), "haarcascade_frontalface_default.xml")
face_cascade = cv2.CascadeClassifier(cascade_path)

# ---------------- Video Capture ----------------
cap = cv2.VideoCapture(0)

# ---------------- Prediction Smoothing ----------------
frame_history = 5
emotion_queue = deque(maxlen=frame_history)
frame_counter = 0
count = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30))

    for (x, y, w, h) in faces:
        # Extract the face region
        face_roi = frame[y:y + h, x:x + w]

        # Resize the face image to the required input size for the model
        face_image = cv2.resize(face_roi, (48, 48))
        face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        face_image = image.img_to_array(face_image)
        face_image = np.expand_dims(face_image, axis=0)
        face_image = np.vstack([face_image])

        # Predict emotion using the loaded model
        predictions = model_best.predict(face_image, verbose=0)
        emotion_label = class_names[np.argmax(predictions)]
        confidence = float(np.max(predictions))

        # Add to queue for smoothing
        # emotion_queue.append(emotion_label)
        # Get most common emotion in queue
        # smoothed_emotion = max(set(emotion_queue), key=emotion_queue.count)

        # Display on frame
        cv2.putText(frame, f'Emotion: {emotion_label}', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, (0, 0, 255), 2)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)

        # Push to Supabase every 10 frames
        if frame_counter % 5 == 0:
            push_emotion_to_supabase(emotion_label, float(confidence))
            count = count + 1
        
        if count > 10 :
            # At the end of initialization, before main loop
            with open("emotion_detect_ready.flag", "w") as f:
                f.write("ready")

            

    frame_counter += 1

    cv2.imshow('Emotion Detection', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
    
    # if count > 10 :
    #     break

cap.release()
cv2.destroyAllWindows()
