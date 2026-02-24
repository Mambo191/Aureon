from typing import List, Dict


MERGE_THRESHOLD = 5   # seconds


def aggregate_sessions(events: List[Dict]) -> List[Dict]:
    """
    Input: list of activity events ordered by timestamp
    Output: collapsed session objects
    """

    if not events:
        return []

    sessions = []
    current = events[0].copy()

    for event in events[1:]:
        same_app = event["app"] == current["app"]
        same_context = event["context"] == current["context"]
        close_time = (event["timestamp"] - current["end"]) <= MERGE_THRESHOLD

        if same_app and same_context and close_time:
            current["end"] = event["end"]
            current["duration"] += event["duration"]
        else:
            sessions.append(current)
            current = event.copy()

    sessions.append(current)
    return sessions
