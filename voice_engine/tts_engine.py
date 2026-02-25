import pyttsx3

engine = pyttsx3.init()
engine.setProperty('rate', 185)

def speak(text: str):
    engine.say(text)
    engine.runAndWait()
