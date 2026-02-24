"""
Terminal UI for displaying Aureon summaries and insights.
"""
from database import db
from processor.summarize import (
    fetch_activity_logs,
    fetch_cadence_logs,
    fetch_latest_user_vibe,
    generate_comprehensive_insight
)
from database.db import get_connection as db_get_connection, insert_user_vibe as db_insert_user_vibe
from collectors.system_flags import is_vibe_due, clear_flag
from datetime import datetime
from typing import Optional, Dict, Any
import sqlite3
import time
from processor.Aureon_talk import chat_with_aureon, aureon_chat_loop
from core.event_bus import event_queue

def prompt_user_vibe() -> Optional[Dict[str, Any]]:
    """
    Prompt the user for a quick vibe check-in.

    Returns:
        Optional[Dict]: Vibe data with keys: energy_level, focus_state, notes
        Returns None if user skips the energy question
    """
    print("\n" + "=" * 50)
    print("  QUICK VIBE CHECK-IN")
    print("=" * 50)

    # Energy level prompt
    energy_input = input("\n  Quick check-in — how's your energy? (1–5, Enter to skip): ").strip()

    # If user presses Enter (empty string), return None
    if energy_input == "":
        print("  ✓ Check-in skipped\n")
        return None

    # Validate energy level
    try:
        energy_level = int(energy_input)
        if not (1 <= energy_level <= 5):
            print("  ❌ Please enter a number between 1 and 5")
            return None
    except ValueError:
        print("  ❌ Please enter a valid number")
        return None

    # Focus state prompt
    focus_state = input("  Focus state? (e.g. focused, distracted, tired): ").strip()

    if not focus_state:
        print("  ❌ Focus state is required")
        return None

    # Optional notes prompt
    notes = input("  Notes (optional, Enter to skip): ").strip()

    # Return the vibe data
    vibe_data = {
        "energy_level": energy_level,
        "focus_state": focus_state,
        "notes": notes if notes else None
    }

    print("  ✓ Vibe recorded\n")
    return vibe_data


def record_vibe_checkin() -> None:
    """
    Record a user vibe and save it to database.
    """
    # Get vibe data from user
    vibe_data = prompt_user_vibe()

    if vibe_data:
        # Save to database
        conn = db_get_connection()
        try:
            db_insert_user_vibe(
                conn,
                energy_level=vibe_data["energy_level"],
                focus_state=vibe_data["focus_state"],
                notes=vibe_data["notes"]
            )
            print("  ✅ Vibe saved successfully!")
            # Clear the due flag when user completes a check-in
            clear_flag("vibe_due", conn)
        except Exception as e:
            print(f"  ❌ Error saving vibe: {e}")
        finally:
            conn.close()


def display_vibe_summary(conn: sqlite3.Connection) -> None:
    """
    Display the latest vibe check-in if it exists.
    """
    latest_vibe = fetch_latest_user_vibe(conn)

    if latest_vibe and latest_vibe.get('energy_level') is not None:
        print("\n  😊 LAST CHECK-IN")
        print("-" * 40)
        print(f"  Energy: {latest_vibe['energy_level']}/5, Focus: {latest_vibe['focus_state']}")

        if latest_vibe.get('notes'):
            print(f"  Notes: {latest_vibe['notes'][:80]}{'...' if len(latest_vibe['notes']) > 80 else ''}")

        # Show how long ago
        if latest_vibe.get('timestamp'):
            checkin_time = datetime.fromtimestamp(latest_vibe['timestamp'])
            time_ago = datetime.now() - checkin_time

            hours = int(time_ago.total_seconds() / 3600)
            minutes = int((time_ago.total_seconds() % 3600) / 60)

            if hours > 0:
                print(f"  Checked in: {hours}h {minutes}m ago")
            else:
                print(f"  Checked in: {minutes}m ago")

        print("-" * 40)


def get_today_minutes() -> int:
    """
    Calculate how many minutes have passed since midnight today.

    Returns:
        int: Minutes since midnight
    """
    now = datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seconds_since_midnight = (now - midnight).total_seconds()
    return int(seconds_since_midnight / 60)


def show_todays_summary() -> None:
    """
    Display today's summary and insight in the terminal.
    Fetches all data from today, computes metrics, and shows insights.
    """
    conn = db.get_connection()

    # Get minutes since midnight (today's data)
    minutes_today = get_today_minutes()

    print("\n" + "=" * 60)
    print("  AUREON - TODAY'S SUMMARY")
    print("=" * 60)
    print(f"  Time window: Since midnight ({minutes_today} minutes ago)\n")

    try:
        # Show latest vibe if exists
        display_vibe_summary(conn)

        # Fetch today's data
        print("\n📊 Fetching data...")
        activity_logs = fetch_activity_logs(conn, minutes_today)
        cadence_logs = fetch_cadence_logs(conn, minutes_today)

        if not activity_logs and not cadence_logs:
            print("\n  ⚠️  No data found for today yet.")
            print("  Start using your computer and data will appear here!\n")
            conn.close()
            return

        # Use the comprehensive insight function
        print("🔍 Analyzing patterns...\n")
        end_time = time.time()
        start_time = end_time - (minutes_today * 60)
        result = generate_comprehensive_insight(conn, start_time, end_time)

        # Display the enhanced insight from comprehensive analysis
        print("-" * 60)
        print("  💡 INSIGHT")
        print("-" * 60)
        print(f"  {result['insight']}")

        # Display baseline level info
        print("\n  📊 BASELINE STATUS")
        print("-" * 60)
        baseline_level = result['baseline_level']
        level_descriptions = {
            "learning_0": "Just starting - minimal data",
            "learning_1": "Beginning patterns - less than 2 hours",
            "learning_2": "Emerging rhythms - less than 8 hours",
            "learning_3": "Short-term baseline - less than 24 hours",
            "learning_4": "Solid baseline - 1-3 days",
            "learning_5": "Established baseline - 3+ days"
        }
        print(f"  Understanding: {level_descriptions.get(baseline_level, baseline_level)}")

        # Show current metrics
        print("\n  📈 CURRENT METRICS")
        print("-" * 60)
        metrics = result['current_metrics']

        intensity = metrics.get('typing_intensity')
        friction = metrics.get('friction_score')
        focus = metrics.get('focus_stability')

        if intensity is not None:
            print(f"  Typing Intensity:    {intensity:.1f} keystrokes/min")
        else:
            print(f"  Typing Intensity:    No recent typing data")

        if friction is not None:
            print(f"  Friction Score:      {friction:.2%}")
        else:
            print(f"  Friction Score:      No friction data")

        if focus is not None:
            print(f"  Focus Stability:     {focus:.1f} app switches/10min")
        else:
            print(f"  Focus Stability:     No focus data")

        # Show state detection
        print("\n  🧠 DETECTED STATE")
        print("-" * 60)
        state_info = result['detected_state']
        print(f"  State:        {state_info['state'].replace('_', ' ').title()}")
        print(f"  Confidence:   {state_info['confidence']:.0%}")

        # Show recommendations
        if state_info['recommendations']:
            print("\n  💡 RECOMMENDATIONS")
            print("-" * 60)
            for i, rec in enumerate(state_info['recommendations'], 1):
                print(f"  {i}. {rec}")

        # Show some stats
        print("\n  📊 STATISTICS")
        print("-" * 60)
        print(f"  Activity Logs:       {len(activity_logs)} entries")
        print(f"  Cadence Logs:        {len(cadence_logs)} entries")

        if activity_logs:
            # Count unique apps
            unique_apps = set(log[2] for log in activity_logs)  # app_name is at index 2
            print(f"  Unique Apps:         {len(unique_apps)}")
            if len(unique_apps) <= 10:
                print(f"  Apps used:           {', '.join(sorted(unique_apps)[:10])}")

        if cadence_logs:
            total_keystrokes = sum(log[1] for log in cadence_logs)
            total_backspaces = sum(log[2] for log in cadence_logs)
            print(f"  Total Keystrokes:    {total_keystrokes:,}")
            print(f"  Total Backspaces:    {total_backspaces:,}")

        print("-" * 60)
        print()

    except Exception as e:
        print(f"\n  ❌ Error: {e}\n")
        import traceback
        traceback.print_exc()

    finally:
        conn.close()


def show_realtime_insight(minutes_window: int = 3) -> None:
    """
    Display insight for the last N minutes (real-time analysis).

    Args:
        minutes_window: Number of minutes to analyze (default: 3)
    """
    conn = db.get_connection()

    print("\n" + "=" * 60)
    print(f"  AUREON - REAL-TIME INSIGHT (Last {minutes_window} minutes)")
    print("=" * 60)

    try:
        # Show latest vibe if exists
        display_vibe_summary(conn)

        # Get comprehensive analysis
        end_time = time.time()
        start_time = end_time - (minutes_window * 60)
        result = generate_comprehensive_insight(conn, start_time, end_time)

        # Display insight
        print(f"\n  {result['insight']}")

        # Show key metrics if available
        metrics = result['current_metrics']
        print("\n  📊 Current Snapshot:")
        for key, value in metrics.items():
            if value is not None:
                formatted_key = key.replace('_', ' ').title()
                if key == 'typing_intensity':
                    print(f"    • {formatted_key}: {value:.1f} keystrokes/min")
                elif key == 'friction_score':
                    print(f"    • {formatted_key}: {value:.2%}")

        # Show state
        state = result['detected_state']['state']
        if not state.startswith('learning_'):
            print(f"\n  🧠 State: {state.replace('_', ' ').title()}")

        print("-" * 60)
        print()

    except Exception as e:
        print(f"\n  ❌ Error: {e}\n")
    finally:
        conn.close()


def main_menu() -> None:
    """
    Main menu for the Aureon terminal app.
    """
    while True:
        # Check for vibe due flag before showing menu
        process_events()
        conn = db.get_connection()
        try:
            if is_vibe_due(conn):
                print("\n" + "=" * 60)
                print("  💭 AUREON - QUICK CHECK-IN AVAILABLE")
                print("=" * 60)
                print("  It's been a while since your last check-in!")
                print("  Would you like to update your vibe now?")
                print("  (You can also select option 2 from the menu)")
                print("=" * 60)

                choice = input("\n  Quick check-in now? (y/N): ").strip().lower()
                if choice in ['y', 'yes']:
                    record_vibe_checkin()
                else:
                    print("  ✓ No problem! Check in anytime with option 2.\n")
                    # Clear the flag since user declined
                    clear_flag("vibe_due", conn)
        finally:
            conn.close()

        print("\n" + "=" * 50)
        print("  AUREON - PRODUCTIVITY ANALYTICS")
        print("=" * 50)
        print("  1. Show Today's Summary")
        print("  2. Quick Vibe Check-in")
        print("  3. Real-time Insight (Last 3 min)")
        print("  4. Talk to Aureon")
        print("  5. Exit")
        print("-" * 50)

        choice = input("  Select option (1-5): ").strip()

        if choice == "1":
            show_todays_summary()
        elif choice == "2":
            record_vibe_checkin()
        elif choice == "3":
            show_realtime_insight(minutes_window=3)
        elif choice == "4":
            conn = db.get_connection()
            aureon_chat_loop(conn)
        elif choice == "5":
            print("\n  👋 Goodbye!\n")
            break
        else:
            print("\n  ❌ Invalid choice. Please enter 1-5.")

def process_events():
    while not event_queue.empty():
        event = event_queue.get()

        if event == "VIBE_DUE":
            record_vibe_checkin()



# Update your main block:
if __name__ == "__main__":
    main_menu()