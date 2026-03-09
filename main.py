import threading
import signal
import sys

from processor.background_processes import background_loop
# from processor.vibe_scheduler import vibe_scheduler_loop
from brain.cognitive_loop import run_cognitive_loop
from ui.terminal import main_menu

stop_event = threading.Event()


def shutdown_handler(sig, frame):
    print("\nShutting down Aureon...")
    stop_event.set()
    sys.exit(0)


signal.signal(signal.SIGTERM, shutdown_handler)


def main():
    print("Starting Aureon System...\n")

    logger_thread = threading.Thread(
        target=background_loop,
        args=(stop_event,),
        daemon=True
    )

    # vibe_thread = threading.Thread(
    #     target=vibe_scheduler_loop,
    #     args=(stop_event,),
    #     daemon=True
    # )

    loop_thread = threading.Thread(target=run_cognitive_loop, daemon=True)

    logger_thread.start()
    # vibe_thread.start()
    loop_thread.start()

    main_menu()


if __name__ == "__main__":
    main()
