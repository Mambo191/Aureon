from .keywords import *
import re


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower())


def classify_context(app: str, title: str, path: str = "") -> str:
    text = normalize(f"{app} {title} {path}")

    if any(k in text for k in STUDY_KEYWORDS):
        return "study"

    if any(k in text for k in WORK_KEYWORDS):
        return "work"

    if any(k in text for k in ENTERTAINMENT_KEYWORDS):
        return "entertainment"

    if any(k in text for k in COMMUNICATION_KEYWORDS):
        return "communication"

    if any(k in text for k in SYSTEM_KEYWORDS):
        return "system"

    return "unknown"
