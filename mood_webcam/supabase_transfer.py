from supabase import create_client, Client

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
