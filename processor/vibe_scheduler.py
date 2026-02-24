# vibe_scheduler.py
"""
Background process for periodic vibe check decisions.
Sets flags when check-ins are due, doesn't interact with user.
"""
import time
from collectors.system_flags import set_flag
from database.db import get_connection
from processor.summarize import fetch_cadence_logs, fetch_latest_user_vibe
from core.event_bus import event_queue

def is_user_busy(conn, check_minutes: int = 5) -> bool:
    """
    Check if user is currently busy (high typing activity).
    """
    cadence_logs = fetch_cadence_logs(conn, check_minutes)

    if not cadence_logs:
        return False  # No typing activity = not busy

    total_keystrokes = sum(log[1] for log in cadence_logs)
    keystrokes_per_minute = total_keystrokes / check_minutes

    return keystrokes_per_minute > 40  # Busy if > 40 keystrokes/minute


def should_prompt_now(conn) -> bool:
    """
    Determine if we should set vibe_due flag.
    """
    latest_vibe = fetch_latest_user_vibe(conn)

    if not latest_vibe:
        return True  # Never checked in

    last_time = latest_vibe.get('timestamp')
    if not last_time:
        return True

    current_time = time.time()
    minutes_since_last = (current_time - last_time) / 60

    if minutes_since_last < 5:
        return False

    if is_user_busy(conn, check_minutes=3):
        return False

    return True


def vibe_scheduler_loop(stop_event):
    last_prompt_time = 0
    prompt_interval = 1800

    while not stop_event.is_set():
        try:
            if time.time() - last_prompt_time >= prompt_interval:
                conn = get_connection()
                try:
                    if should_prompt_now(conn):
                        if "VIBE_DUE" not in event_queue:
                            event_queue.put("VIBE_DUE")
                        last_prompt_time = time.time()
                finally:
                    conn.close()

            time.sleep(30)

        except Exception:
            time.sleep(30)



if __name__ == "__main__":
    print("Starting vibe scheduler (decision engine only)...")
    vibe_scheduler_loop()