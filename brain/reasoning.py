from collections import defaultdict


def summarize_sessions(sessions):
    total = defaultdict(float)

    for s in sessions:
        total[s["context"]] += s["duration"]

    return dict(total)


def generate_insight(sessions):
    if not sessions:
        return "No usable activity detected."

    summary = summarize_sessions(sessions)

    dominant = max(summary, key=summary.get)

    if dominant == "study":
        return "You spent most of your time studying. Strong focus — this looks like a serious grind session."
    if dominant == "work":
        return "Looks like deep work mode. Solid productivity detected."
    if dominant == "entertainment":
        return "Mostly entertainment activity — might be a recharge session."
    if dominant == "communication":
        return "Heavy social interaction today."
    if dominant == "system":
        return "System-heavy session — probably setup or troubleshooting."

    return "Your activity today was pretty mixed. No strong pattern detected."


def detect_ambiguity(title):
    ambiguous = ["new tab", "untitled", "unknown", "blank"]
    return any(k in title.lower() for k in ambiguous)
