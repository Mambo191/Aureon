import re

COMMANDS = {
    "save_memory": [
        "remember this",
        "save this",
        "remember that",
        "save that",
        "don't forget"
    ],
    "show_summary": [
        "what did i do",
        "show summary",
        "today summary"
    ],
    "vibe_check": [
        "how am i doing",
        "my vibe",
        "check my vibe"
    ]
}


def detect_command(text: str):
    text = text.lower()

    for cmd, triggers in COMMANDS.items():
        for phrase in triggers:
            if phrase in text:
                return cmd

    return "chat"
