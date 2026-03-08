import time
from database.db import get_connection
from llm.insight_agent import fetch_recent_logs
from brain.pipeline import process_logs
from brain.memory_engine import commit_memories

LOOP_INTERVAL = 180  # 3 minutes


def run_cognitive_loop():

    conn = get_connection()

    print("[AUREON] Cognitive loop started.")

    while True:

        try:
            # 1️⃣ Observe activity
            raw_logs = fetch_recent_logs(conn)

            if not raw_logs:
                time.sleep(LOOP_INTERVAL)
                continue

            # 2️⃣ Analyze behavior
            brain_state = process_logs(raw_logs, confirm_memories=False)

            # 3️⃣ Learn from behavior
            brain_state = process_logs(raw_logs, confirm_memories=False)

            commit_memories(brain_state["memories"])

            # 4️⃣ Generate insight
            insight = brain_state["insight"]

            print(f"[AUREON INSIGHT] {insight}")

        except Exception as e:
            print(f"[AUREON ERROR] {e}")

        time.sleep(LOOP_INTERVAL)