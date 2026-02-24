import speech_recognition as sr
import pyttsx3
import webbrowser
import os
import subprocess
from pathlib import Path

engine = pyttsx3.init()


def speak(text):
    print(f"Aureon: {text}")
    engine.say(text)
    engine.runAndWait()


def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\nListening...")
        r.pause_threshold = 0.8  # Slightly faster for "live" feel
        audio = r.listen(source)
    try:
        query = r.recognize_google(audio, language='en-in')
        return query.lower()
    except:
        return "None"


def handle_live_notepad():
    # This finds the correct Desktop path even if you use OneDrive
    desktop = Path(os.path.expanduser("~")) / "Desktop"
    save_folder = desktop / "saved_stuff"

    # parents=True ensures it creates any missing folders in the path
    save_folder.mkdir(parents=True, exist_ok=True)

    file_path = save_folder / "live_note.txt"

    speak("Opening notepad. Tell me what to write.")

    # Create the file so Notepad can open it
    if not file_path.exists():
        with open(file_path, "w") as f:
            f.write("--- Aureon Live Session ---\n")

    subprocess.Popen(['notepad.exe', str(file_path)])

    while True:
        content = listen()
        if content == "none":
            continue

        if 'save note' in content or 'exit' in content:
            speak("Note saved.")
            break

        # Append the speech to the file
        with open(file_path, "a") as f:
            f.write(content + "\n")
        print(f"Typed: {content}")


def create_python_file():
    # Use the same robust path logic
    desktop = Path(os.path.expanduser("~")) / "Desktop"
    file_path = desktop / "main.py"

    template = "# Created by Aureon\n\nprint('Aureon System Ready')"

    with open(file_path, "w") as f:
        f.write(template)

    speak("I created main dot p y on your desktop.")
    subprocess.Popen(['notepad.exe', str(file_path)])

def main():
    speak("Aureon system active.")

    while True:
        command = listen()

        if 'open youtube' in command:
            speak("Okay")
            webbrowser.open("https://www.youtube.com")

        elif 'open instagram' in command:
            speak("Okay")
            webbrowser.open("https://www.instagram.com")

        elif 'open tiktok' in command:
            speak("Okay")
            webbrowser.open("https://www.tiktok.com")

        # --- NEW FEATURES ---
        elif 'save this' in command or 'open notepad' in command:
            handle_live_notepad()

        elif 'make a main' in command or 'create python file' in command:
            create_python_file()

        elif 'stop' in command or 'exit' in command:
            speak("Shutting down. Goodbye.")
            break


if __name__ == "__main__":
    main()
# import os
#
# FFMPEG_DIR = r"C:\Users\ELITEBOOK i5\ffmpeg\bin"
#
# os.environ["PATH"] = FFMPEG_DIR + os.pathsep + os.environ.get("PATH", "")
#
# import sounddevice as sd
# import numpy as np
# import whisper
# import scipy.io.wavfile as wav
# import tempfile
# import os
# import pyttsx3
# import webbrowser
# from pathlib import Path
# import threading
#
# engine = pyttsx3.init()
# model = whisper.load_model("base")  # Offline Whisper
#
#
# def speak(text):
#     print(f"Aureon: {text}")
#     engine.say(text)
#     engine.runAndWait()
#
#
# def listen(duration=5, samplerate=16000):
#     """Offline listening with Whisper"""
#     print("🎙 Listening...")
#     recording = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype=np.float32)
#     sd.wait()
#
#     with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
#         wav.write(temp_file.name, samplerate, recording)
#         temp_name = temp_file.name
#
#     try:
#         result = model.transcribe(temp_name)
#         return result["text"].strip().lower()
#     finally:
#         os.unlink(temp_name)
#
#
# def handle_notepad():
#     desktop = Path(os.path.expanduser("~")) / "Desktop" / "saved_stuff"
#     desktop.mkdir(parents=True, exist_ok=True)
#     file_path = desktop / "live_note.txt"
#
#     speak("Opening notepad. Tell me what to write.")
#     if not file_path.exists():
#         with open(file_path, "w") as f:
#             f.write("--- Aureon Live Session ---\n")
#     os.startfile(file_path)
#
#     while True:
#         content = listen(duration=4)
#         if 'save note' in content or 'exit' in content:
#             speak("Note saved.")
#             break
#         with open(file_path, "a") as f:
#             f.write(content + "\n")
#         print(f"Typed: {content}")
#
#
# def wake_word_listener():
#     """Runs continuously in a thread to detect wake word"""
#     while True:
#         print("We in")
#         text = listen(duration=10)
#         print(text, "Yeah")
#         if "arise" in text:
#             speak("Yes?")
#             command = listen(duration=5)
#             handle_command(command)
#
#
# def handle_command(command):
#     if 'open youtube' in command:
#         speak("Opening YouTube")
#         webbrowser.open("https://www.youtube.com")
#     elif 'open notepad' in command:
#         handle_notepad()
#     elif 'create python file' in command:
#         desktop = Path(os.path.expanduser("~")) / "Desktop" / "main.py"
#         with open(desktop, "w") as f:
#             f.write("# Created by Aureon\nprint('Aureon System Ready')")
#         speak("Python file created on Desktop.")
#         os.startfile(desktop)
#     elif 'exit' in command or 'stop' in command:
#         speak("Shutting down.")
#         os._exit(0)  # Force stop the thread
#
#
# if __name__ == "__main__":
#     speak("Aureon offline agent active.")
#     threading.Thread(target=wake_word_listener, daemon=True).start()
#
#     # Keep main thread alive
#     while True:
#         pass
