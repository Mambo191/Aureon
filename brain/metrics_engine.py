def generate_metrics(sessions):
    """
    Converts aggregated sessions into cognitive metrics.

    Returns:
    {
        "focus": float (0–1),
        "switching": int,
        "work_time": int,
        "study_time": int,
        "entertainment_time": int,
        "total_time": int
    }
    """

    total_time = 0
    work_time = 0
    study_time = 0
    entertainment_time = 0
    switching = max(0, len(sessions) - 1)

    for s in sessions:
        d = s["duration"]
        total_time += d

        if s["context"] == "work":
            work_time += d
        elif s["context"] == "study":
            study_time += d
        elif s["context"] == "entertainment":
            entertainment_time += d

    focus = 0.0
    if total_time:
        focus = (work_time + study_time) / total_time

    return {
        "focus": round(focus, 3),
        "switching": switching,
        "work_time": work_time,
        "study_time": study_time,
        "entertainment_time": entertainment_time,
        "total_time": total_time
    }
