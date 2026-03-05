# commands.py
import logging
from rapidfuzz import process, fuzz
from voice_engine.voice_engine_v2 import speak

# -------------------------
# SETUP
# -------------------------

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s: %(message)s')
logger = logging.getLogger("commands")

# -------------------------
# COMMAND MAP (with fuzzy alternatives)
# -------------------------

# key = canonical command, values = common mishearings / alternatives
COMMAND_MAP = {
    "open notepad": ["open note pad", "open note pad.", "open notepad", "open notepadd", "open not pad"],
    "save note": ["save note", "save node", "see you note", "even note", "save not"],
    "close notepad": ["close note pad", "close notepad", "close note", "close not pad"],
    "delete note": ["delete note", "del note", "delete not", "delete node"],
    "start timer": ["start timer", "star timer", "start the timer", "start timmer"],
    "stop timer": ["stop timer", "stop the timmer", "stop time", "stop timr"],
    "summarize": ["summarize", "summer eyes", "sum marize", "summarise"],
    "define": ["define", "definition", "define this", "de fine"],
    "stop aureon": ["stop aureon", "stop oren", "stop our eon", "stop auron"]
}

# -------------------------
# FUZZY MATCHING
# -------------------------

def match_command(text: str, threshold=80):
    """
    Fuzzy match the transcript text to a command.
    Returns the canonical command string if a match is found.
    """
    text = text.lower().strip()
    # Flatten all alternatives with canonical mapping
    flat_map = {alt: cmd for cmd, alts in COMMAND_MAP.items() for alt in alts}

    # Use rapidfuzz to find the best match
    best_match, score, _ = process.extractOne(
        query=text,
        choices=list(flat_map.keys()),
        scorer=fuzz.ratio
    )

    if score >= threshold:
        canonical = flat_map[best_match]
        logger.info(f"Fuzzy match: '{text}' → '{canonical}' ({score}%)")
        return canonical

    return None

# -------------------------
# COMMAND EXECUTION
# -------------------------

def execute_command(command: str):
    """
    Map canonical command to actual action.
    """
    if command == "open notepad":
        speak("Opening Notepad...")
        # TODO: actual system action
    elif command == "save note":
        speak("Saving your note...")
    elif command == "close notepad":
        speak("Closing Notepad...")
    elif command == "delete note":
        speak("Deleting note...")
    elif command == "start timer":
        speak("Timer started.")
    elif command == "stop timer":
        speak("Timer stopped.")
    elif command == "summarize":
        speak("Summarizing content...")
    elif command == "define":
        speak("Looking up definition...")
    elif command == "stop aureon":
        speak("Shutting down Aureon voice commands.")
        # Optional: signal main loop to stop
    else:
        speak(f"Unknown command: {command}")

# -------------------------
# PARSE FUNCTION
# -------------------------

def parse_command(transcript_text: str):
    command = match_command(transcript_text)
    if command:
        execute_command(command)
        return True
    return False

# -------------------------
# TEST
# -------------------------

if __name__ == "__main__":
    test_inputs = [
        "open note pad",
        "see you note",
        "star timer",
        "stop our eon",
        "summer eyes"
    ]

    for t in test_inputs:
        print(f"Input: {t}")
        parse_command(t)