import os
import threading
import numpy as np
import sounddevice as sd
import keyboard
import requests
import pyttsx3
from faster_whisper import WhisperModel
from voice_engine.commands import parse_command

# -------------------------
# CONFIG
# -------------------------

SAMPLE_RATE = 16000
MODEL_SIZE = "small"
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

# -------------------------
# INIT
# -------------------------

print("Loading faster-whisper...")
model = WhisperModel(MODEL_SIZE, compute_type="int8")
print("Model loaded.")

engine = pyttsx3.init()


def speak(text):
    print(f"Aureon: {text}")
    engine.say(text)
    engine.runAndWait()


# -------------------------
# RECORD (Push-to-Talk)
# -------------------------

def record_audio():
    print("🎙 Hold V to talk")

    frames = []

    # Wait until key is pressed
    keyboard.wait("v")

    print("🎙 Listening... (release V to stop)")

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1) as stream:
        while keyboard.is_pressed("v"):
            data, _ = stream.read(1024)
            frames.append(data.copy())

    print("🛑 Processing...")

    if not frames:
        return None

    audio = np.concatenate(frames, axis=0).flatten()

    # Limit max length to prevent memory explosions (10 sec max)
    max_samples = SAMPLE_RATE * 10
    if len(audio) > max_samples:
        audio = audio[:max_samples]

    return audio


# -------------------------
# OFFLINE STT
# -------------------------

def transcribe_offline(audio):
    segments, info = model.transcribe(
        audio,
        language="en",
        beam_size=5,
        vad_filter=True
    )
    text = " ".join([seg.text for seg in segments]).strip()
    return text


# -------------------------
# ONLINE FALLBACK
# -------------------------

def transcribe_online(audio):
    if not DEEPGRAM_API_KEY:
        return None

    import io
    import wave

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "audio/wav"
    }

    response = requests.post(
        "https://api.deepgram.com/v1/listen",
        headers=headers,
        data=buffer.getvalue()
    )

    if response.status_code == 200:
        return response.json()["results"]["channels"][0]["alternatives"][0]["transcript"]

    return None


# -------------------------
# TEST LOOP
# -------------------------

def test_loop():
    speak("Voice system ready.")

    while True:
        audio = record_audio()
        text = transcribe_offline(audio)

        if not text or len(text) < 3:
            print("⚠ Trying online fallback...")
            text = transcribe_online(audio)
            if text:
                text = parse_command(text)

        if text:
            print("You said:", text)
            speak(f"I heard {text}")
        else:
            print("❌ Could not transcribe.")


if __name__ == "__main__":
    test_loop()