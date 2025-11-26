import paho.mqtt.client as mqtt
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import collections
import json

BROKER = "broker.hivemq.com"
TOPIC = "eeg/data"

data = collections.deque([0]*100, maxlen=100)

def on_connect(client, userdata, flags, rc):
    print(f"Connected with result code {rc}")
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        json_data = json.loads(payload)
        value = float(json_data["eeg"])
        data.append(value)
    except (ValueError, KeyError, json.JSONDecodeError):
        pass

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, 1883, 60)
client.loop_start()

fig, ax = plt.subplots()
line, = ax.plot(data)
ax.set_ylim(0, 4000)  # ADC range for ESP32 analogRead

def update(frame):
    line.set_ydata(data)
    return line,

ani = FuncAnimation(fig, update, interval=50)
plt.title("Live EEG Data from ESP32")
plt.xlabel("Samples")
plt.ylabel("ADC Value")
plt.show()

client.loop_stop()
client.disconnect()
