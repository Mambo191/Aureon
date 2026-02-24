import time
from database import db
from collectors.activity import log_activity, get_active_window
from collectors.cadence import start_listener, flush_to_db, get_counts, stop_listener


def background_loop(stop_event):
    conn = db.get_connection()

    start_listener()

    last_cadence_flush = time.time()
    cadence_flush_interval = 10

    try:
        while not stop_event.is_set():
            window_info = get_active_window()
            log_activity(conn)

            current_time = time.time()
            if int(current_time - last_cadence_flush) >= cadence_flush_interval:
                counts = get_counts()
                if counts["keystrokes_count"] > 0 or counts["backspace_count"] > 0:
                    flush_to_db(conn)
                last_cadence_flush = current_time

            time.sleep(1)

    finally:
        counts = get_counts()
        if counts["keystrokes_count"] > 0 or counts["backspace_count"] > 0:
            flush_to_db(conn)

        stop_listener()
        conn.close()
