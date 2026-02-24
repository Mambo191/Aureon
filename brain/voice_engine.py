import os
import queue
import sounddevice as sd
import json
import whisper
import pyttsx3
import webbrowser
from pathlib import Path
from vosk import Model, KaldiRecognizer

# --- Init Engines ---
engine = pyttsx3.init()
whisper_model = whisper.load_model("tiny")  # much faster than base
vosk_model_path = r"C:\Users\ELITEBOOK i5\vosk-model-small-en-us-0.22"  # adjust to your path

vosk_model = Model(vosk_model_path)
q = queue.Queue()


# --- Audio Callback for VOSK ---
def audio_callback(indata, frames, time, status):
    if status:
        print(status)
    q.put(bytes(indata))


# --- Speak Helper ---
def speak(text):
    print(f"Aureon: {text}")
    engine.say(text)
    engine.runAndWait()


# --- Whisper Command Transcribe ---
def transcribe_command(duration=5, samplerate=16000):
    print("🎙 Listening for command...")
    recording = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()

    import tempfile, scipy.io.wavfile as wav
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
        wav.write(temp_file.name, samplerate, recording)
        temp_name = temp_file.name

    try:
        result = whisper_model.transcribe(temp_name)
        return result["text"].strip().lower()
    finally:
        os.unlink(temp_name)


# --- Handle Commands ---
def handle_command(command):
    if 'open youtube' in command:
        speak("Opening YouTube")
        webbrowser.open("https://www.youtube.com")
    elif 'open notepad' in command:
        desktop = Path(os.path.expanduser("~")) / "Desktop" / "live_note.txt"
        desktop.parent.mkdir(exist_ok=True)
        if not desktop.exists():
            desktop.write_text("--- Aureon Live Session ---\n")
        speak("Opening Notepad")
        os.startfile(desktop)
    elif 'exit' in command or 'stop' in command:
        speak("Shutting down.")
        os._exit(0)
    else:
        speak(f"I heard: {command}")


# --- Wake Word Listener ---
def wake_word_listener():
    recognizer = KaldiRecognizer(vosk_model, 16000)
    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16',
                           channels=1, callback=audio_callback):
        print("🟢 Aureon listening for wake word...")
        while True:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get("text", "")
                if "arise" in text:
                    speak("Yes?")
                    command = transcribe_command()
                    handle_command(command)


# --- Main ---
if __name__ == "__main__":
    speak("Aureon offline agent active.")
    wake_word_listener()
