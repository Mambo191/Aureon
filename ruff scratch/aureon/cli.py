"""
Command-line interface for Aureon Digital Pulse MVP.

This is the "Vibe Check" interface:
- Lets the user log a quick energy level (1–5)
- Asks whether the last block felt like flow or a grind
- Optionally links the check to a simple task description

Run this from the project root with:
    python -m aureon.cli
"""

from datetime import datetime

from .metadata import EnergyLevel, SessionVibe, VibeCheck, TaskIntent
from .storage import init_db, get_connection


def prompt_int(prompt: str, min_value: int, max_value: int) -> int:
    """Ask the user for an integer between min_value and max_value."""

    while True:
        raw = input(f"{prompt} ({min_value}-{max_value}): ").strip()
        try:
            value = int(raw)
            if min_value <= value <= max_value:
                return value
        except ValueError:
            pass
        print(f"Please enter a number between {min_value} and {max_value}.")


def prompt_choice(prompt: str, choices: dict) -> str:
    """
    Ask the user to choose from a small set of options.

    Example:
        prompt_choice("Flow or grind?", {"f": "flow", "g": "grind"})
    """

    keys = "/".join(choices.keys())
    while True:
        raw = input(f"{prompt} [{keys}]: ").strip().lower()
        if raw in choices:
            return choices[raw]
        print(f"Please choose one of: {keys}")


def save_vibe_check(vibe_check: VibeCheck) -> None:
    """Persist a VibeCheck record in SQLite."""

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO vibe_check (created_at, energy, vibe, related_task_intent_id)
        VALUES (?, ?, ?, ?)
        """,
        (
            vibe_check.created_at.isoformat(),
            int(vibe_check.energy),
            vibe_check.vibe.value,
            vibe_check.related_task_intent_id,
        ),
    )
    conn.commit()
    conn.close()


def save_task_intent(intent: TaskIntent) -> int:
    """Persist a TaskIntent and return its new id."""

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO task_intent (
            created_at,
            planned_start,
            planned_duration_minutes,
            description
        ) VALUES (?, ?, ?, ?)
        """,
        (
            intent.created_at.isoformat(),
            intent.planned_start.isoformat(),
            intent.planned_duration_minutes,
            intent.description,
        ),
    )
    intent_id = cur.lastrowid
    conn.commit()
    conn.close()
    return intent_id


def run_vibe_check_loop() -> None:
    """
    Minimal "Digital Pulse" loop.

    For now:
    - Ask for energy level
    - Ask flow vs grind
    - Optional: ask what you were working on
    - Save it to the local database
    """

    init_db()

    print("=== Aureon Digital Pulse ===")
    print("Quick vibe check. Press Ctrl+C to exit.\n")

    try:
        while True:
            energy_value = prompt_int("Energy level", 1, 5)
            vibe_choice = prompt_choice(
                "How did that block feel? (flow / grind / mixed)",
                {"f": "flow", "g": "grind", "m": "mixed"},
            )

            # Map to enums
            energy = EnergyLevel(energy_value)
            if vibe_choice == "flow":
                vibe = SessionVibe.FLOW
            elif vibe_choice == "grind":
                vibe = SessionVibe.GRIND
            else:
                vibe = SessionVibe.MIXED

            description = input(
                "Optional: short description of what you just worked on (or leave blank): "
            ).strip()
            related_task_id = None

            if description:
                now = datetime.now()
                # For MVP, we treat this as a simple intent that started now.
                intent = TaskIntent(
                    id=None,
                    created_at=now,
                    planned_start=now,
                    planned_duration_minutes=30,  # default guess
                    description=description,
                )
                related_task_id = save_task_intent(intent)

            vibe_check = VibeCheck(
                id=None,
                created_at=datetime.now(),
                energy=energy,
                vibe=vibe,
                related_task_intent_id=related_task_id,
            )
            save_vibe_check(vibe_check)

            print("Saved. Check back in after your next block.\n")

    except KeyboardInterrupt:
        print("\nExiting Aureon Digital Pulse. Take care.")


if __name__ == "__main__":
    run_vibe_check_loop()


