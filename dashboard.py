import streamlit as st
import pandas as pd
import time
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY

# ---------------- Supabase Setup ----------------
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Emotion Dashboard", layout="wide")

st.title("🧠 Emotion Monitoring Dashboard")

# Auto-refresh every 5 seconds
st_autorefresh = st.sidebar.slider("Refresh every (seconds)", 2, 20, 5)

# ---------------- Fetch Data ----------------
def fetch_latest_emotions():
    camera = supabase.table("emotions").select("*").order("id", desc=True).limit(1).execute()
    voice = supabase.table("voice_emotion").select("*").order("id", desc=True).limit(1).execute()
    final = supabase.table("final_emotion").select("*").order("id", desc=True).limit(1).execute()
    return (
        camera.data[0] if camera.data else None,
        voice.data[0] if voice.data else None,
        final.data[0] if final.data else None
    )

def fetch_emotion_history(limit=30):
    cam = supabase.table("emotions").select("*").order("id", desc=True).limit(limit).execute()
    voi = supabase.table("voice_emotion").select("*").order("id", desc=True).limit(limit).execute()
    fin = supabase.table("final_emotion").select("*").order("id", desc=True).limit(limit).execute()
    return cam.data, voi.data, fin.data

# ---------------- Layout ----------------
col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("🎥 Camera Emotion")
    cam, voi, fin = fetch_latest_emotions()
    if cam:
        st.metric(label="Current", value=cam["emotion"])
        st.write(f"Detected at: {cam['created_at']}")
    else:
        st.warning("No camera emotion data")

with col2:
    st.subheader("🎤 Voice Emotion")
    if voi:
        st.metric(label="Current", value=voi["emotion"])
        st.write(f"Detected at: {voi['created_at']}")
    else:
        st.warning("No voice emotion data")

with col3:
    st.subheader("🧾 Final Smoothed Emotion")
    if fin:
        st.metric(label="Final", value=fin["emotion"])
        st.write(f"Smoothed at: {fin['created_at']}")
    else:
        st.warning("No final emotion data")

# ---------------- Trends ----------------
st.markdown("---")
st.subheader("📊 Emotion Trends")

cam_hist, voi_hist, fin_hist = fetch_emotion_history(30)

def df_from_records(records, source):
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    df["source"] = source
    return df[["created_at", "emotion", "source"]]

df_cam = df_from_records(cam_hist, "camera")
df_voi = df_from_records(voi_hist, "voice")
df_fin = df_from_records(fin_hist, "final")

df_all = pd.concat([df_cam, df_voi, df_fin])

if not df_all.empty:
    df_all["created_at"] = pd.to_datetime(df_all["created_at"])
    st.line_chart(df_all, x="created_at", y="emotion", color="source")
else:
    st.info("No history yet")

# ---------------- Logs ----------------
st.markdown("---")
st.subheader("📜 Emotion Logs")

if not df_all.empty:
    st.dataframe(df_all.sort_values("created_at", ascending=False), use_container_width=True)
else:
    st.info("No logs available")
