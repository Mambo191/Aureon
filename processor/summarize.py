"""
Functions to fetch and summarize activity, cadence, and vibe data with historical comparison.
Handles cold-start phase with insufficient data gracefully.
"""
import sqlite3
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from database import db
from llm.insight_agent import get_insight
from datetime import datetime


# Constants for baseline readiness
MIN_BASELINE_MINUTES = 30  # At least 2 hours of data
MIN_CADENCE_SAMPLES = 100   # At least 100 keystroke samples
BASELINE_WINDOW_HOURS = 24  # Use last 24 hours for short-term baseline
USE_LLM = True # Set to this by default n changed if something changes


def has_sufficient_baseline(conn: sqlite3.Connection) -> bool:
    """
    Check if there's sufficient data to form a meaningful baseline.

    Args:
        conn: SQLite database connection

    Returns:
        bool: True if sufficient baseline data exists
    """
    cursor = conn.cursor()

    # Check total activity duration
    cursor.execute("""
        SELECT COUNT(*), SUM(duration) 
        FROM activity_logs
    """)
    activity_count, total_duration = cursor.fetchone()

    # Check cadence samples
    cursor.execute("""
        SELECT SUM(keystrokes_count)
        FROM cadence_logs
    """)
    total_keystrokes = cursor.fetchone()[0] or 0

    # Check time span of data
    cursor.execute("""
        SELECT MIN(timestamp), MAX(timestamp)
        FROM activity_logs
        WHERE timestamp IS NOT NULL
    """)
    min_time, max_time = cursor.fetchone()

    if min_time is None or max_time is None:
        return False

    time_span_hours = (float(max_time) - float(min_time)) / 3600

    # Criteria for sufficient baseline
    has_enough_time = time_span_hours >= (MIN_BASELINE_MINUTES / 60)
    has_enough_keystrokes = total_keystrokes >= MIN_CADENCE_SAMPLES
    has_some_activity = activity_count >= 5

    return has_enough_time and has_enough_keystrokes and has_some_activity


def fetch_activity_logs(conn: sqlite3.Connection, minutes: int) -> list:
    """
    Fetch activity logs from the last N minutes.

    Args:
        conn: SQLite database connection
        minutes: Number of minutes to look back

    Returns:
        list: List of tuples containing (id, timestamp, app_name, window_title, duration)
    """
    current_time = time.time()
    cutoff_time = current_time - (minutes * 60)  # Convert minutes to seconds
    cutoff_time_str = str(cutoff_time)

    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, timestamp, app_name, window_title, duration
        FROM activity_logs
        WHERE CAST(timestamp AS REAL) >= ?
        ORDER BY timestamp ASC
    """, (cutoff_time_str,))

    return cursor.fetchall()


def fetch_cadence_logs(conn: sqlite3.Connection, minutes: int) -> list:
    """
    Fetch cadence logs from the last N minutes.

    Args:
        conn: SQLite database connection
        minutes: Number of minutes to look back

    Returns:
        list: List of tuples containing (timestamp, keystrokes_count, backspace_count)
    """
    current_time = time.time()
    cutoff_time = current_time - (minutes * 60)  # Convert minutes to seconds
    cutoff_time_str = str(cutoff_time)

    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, keystrokes_count, backspace_count
        FROM cadence_logs
        WHERE CAST(timestamp AS REAL) >= ?
            AND keystrokes_count > 0
        ORDER BY timestamp ASC
    """, (cutoff_time_str,))

    return cursor.fetchall()

def fetch_latest_user_vibe(conn: sqlite3.Connection) -> dict[str, float | None | Any] | None:
    """
    Fetch the most recent user vibe entry.

    Args:
        conn: SQLite database connection

    Returns:
        tuple: (timestamp, energy_level, focus_state, notes) or None if no entries exist
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, energy_level, focus_state, notes
        FROM user_vibes
        ORDER BY CAST(timestamp AS REAL) DESC
        LIMIT 1
    """)

    result = cursor.fetchone()
    if result is None:
        return None

        # Convert tuple to dictionary
    return {
        'timestamp': float(result[0]) if result[0] else None,
        'energy_level': result[1],
        'focus_state': result[2],
        'notes': result[3]
    }


def parse_time_range(start_str: str, end_str: str) -> tuple[float, float]:
    """
    Convert human-readable times (HH:MM) to Unix timestamps for today.

    Example:
        parse_time_range("09:00", "11:00")
    """
    fmt = "%H:%M"
    now = datetime.now()
    start_dt = datetime.strptime(start_str, fmt).replace(
        year=now.year, month=now.month, day=now.day
    )
    end_dt = datetime.strptime(end_str, fmt).replace(
        year=now.year, month=now.month, day=now.day
    )
    return start_dt.timestamp(), end_dt.timestamp()


def compute_typing_intensity(cadence_logs: list, time_window_minutes: int) -> Optional[float]:
    """
    Compute typing intensity (keystrokes per minute).

    Args:
        cadence_logs: List of cadence log tuples (timestamp, keystrokes_count, backspace_count)
        time_window_minutes: Time window in minutes used for the logs

    Returns:
        float: Keystrokes per minute, or None if no data or time window is 0
    """
    if not cadence_logs:
        return None

    active_seconds = 0
    total_keystrokes = 0

    for ts, keys, _ in cadence_logs:
        if keys > 0:
            active_seconds += 1
            total_keystrokes += keys

    if active_seconds == 0:
        return None

    return total_keystrokes / (active_seconds / 60)


def compute_friction_score(cadence_logs: list) -> Optional[float]:
    """
    Compute friction score (backspaces / keystrokes).
    Higher score = more corrections = more friction/distraction.

    Args:
        cadence_logs: List of cadence log tuples (timestamp, keystrokes_count, backspace_count)

    Returns:
        float: Friction score (0.0 to 1.0), or None if no keystrokes
    """
    if not cadence_logs:
        return None

    total_keystrokes = sum(log[1] for log in cadence_logs)  # Sum keystrokes_count
    total_backspaces = sum(log[2] for log in cadence_logs)  # Sum backspace_count

    if total_keystrokes == 0:
        return None

    return total_backspaces / total_keystrokes


def compute_focus_stability(activity_logs: list, window_minutes: int = 10) -> Optional[float]:
    """
    Compute focus stability (app switches per 10 minutes).
    Lower switches = more stable focus.

    Args:
        activity_logs: List of activity log tuples (id, timestamp, app_name, window_title, duration)
        window_minutes: Time window in minutes (default: 10)

    Returns:
        float: Number of app switches per 10 minutes, or None if insufficient data
    """
    if not activity_logs or len(activity_logs) < 2:
        return None

    # Count app switches (when app_name changes)
    app_switches = 0
    previous_app = None

    for log in activity_logs:
        current_app = log[2]  # app_name is at index 2

        if previous_app is not None and current_app != previous_app:
            app_switches += 1

        previous_app = current_app

    # Normalize to per 10 minutes if window is different
    if window_minutes != 10:
        # Scale to 10 minutes: (switches / window_minutes) * 10
        return (app_switches / window_minutes) * 10

    return float(app_switches)


@dataclass
class ComparisonMetrics:
    """Store comparison results between current and historical data"""
    typing_intensity_delta: Optional[float]
    friction_score_delta: Optional[float]
    focus_stability_delta: Optional[float]
    current_values: Dict[str, Optional[float]]
    baseline_metrics: Dict[str, Optional[float]]
    percent_change: Dict[str, Optional[float]]
    is_significant_change: Dict[str, bool]
    baseline_level: str


@dataclass
class UserState:
    """Detected user state based on patterns"""
    state: str  # 'observing', 'flow_state', 'burnout', 'burnout_risk', 'recovery_day', 'normal'
    confidence: float  # 0.0 to 1.0
    supporting_metrics: Dict[str, Optional[float]]
    recommendations: List[str]


def get_baseline_level(conn: sqlite3.Connection) -> str:
    """
    Determine the current level of baseline understanding.
    Returns a string describing the maturity level.
    """
    cursor = conn.cursor()

    # Check total activity duration
    cursor.execute("""
        SELECT COUNT(*), SUM(duration) 
        FROM activity_logs
    """)
    activity_count, total_duration = cursor.fetchone()
    total_duration = total_duration or 0

    # Check cadence samples
    cursor.execute("""
        SELECT SUM(keystrokes_count)
        FROM cadence_logs
    """)
    total_keystrokes = cursor.fetchone()[0] or 0

    # Check time span of data
    cursor.execute("""
        SELECT MIN(timestamp), MAX(timestamp)
        FROM activity_logs
        WHERE timestamp IS NOT NULL
    """)
    min_time, max_time = cursor.fetchone()

    if min_time is None or max_time is None:
        return "learning_0"  # No data at all

    time_span_hours = (float(max_time) - float(min_time)) / 3600

    # Define 6 progressive levels
    levels = [
        "learning_0",  # < 30 minutes
        "learning_1",  # 30 min - 2 hours
        "learning_2",  # 2-8 hours
        "learning_3",  # 8-24 hours
        "learning_4",  # 1-3 days
        "learning_5",  # 3+ days
    ]

    # Determine level based on combined factors
    if time_span_hours < 0.5 or total_keystrokes < 20:
        return levels[0]  # Just starting

    if time_span_hours < 2 or total_keystrokes < 100:
        return levels[1]  # Minimal data

    if time_span_hours < 8 or total_keystrokes < 500:
        return levels[2]  # Getting there

    if time_span_hours < 24 or total_keystrokes < 2000:
        return levels[3]  # Good short-term baseline

    if time_span_hours < 72:  # 3 days
        return levels[4]  # Solid baseline forming

    return levels[5]  # Established baseline


def is_baseline_ready(baseline_level: str) -> bool:
    """
    Convert baseline level to boolean for existing logic.
    Levels 4+ are considered "ready" for advanced analysis.
    """
    ready_levels = ["learning_4", "learning_5"]
    return baseline_level in ready_levels

def get_recent_baseline(conn: sqlite3.Connection, hours_back: int = BASELINE_WINDOW_HOURS) -> Dict[str, Optional[float]]:
    """
    Compute baseline metrics from recent data (last N hours).

    Args:
        conn: SQLite database connection
        hours_back: Number of hours to look back for baseline

    Returns:
        dict: Baseline metrics for typing_intensity, friction_score, focus_stability
    """
    current_time = time.time()
    cutoff_time = current_time - (hours_back * 3600)
    cutoff_time_str = str(cutoff_time)

    cursor = conn.cursor()

    # Get cadence logs for baseline period
    cursor.execute("""
        SELECT timestamp, keystrokes_count, backspace_count
        FROM cadence_logs
        WHERE CAST(timestamp AS REAL) >= ?
        ORDER BY timestamp ASC
    """, (cutoff_time_str,))

    baseline_cadence = cursor.fetchall()

    # Get activity logs for baseline period
    cursor.execute("""
        SELECT id, timestamp, app_name, window_title, duration
        FROM activity_logs
        WHERE CAST(timestamp AS REAL) >= ?
        ORDER BY timestamp ASC
    """, (cutoff_time_str,))

    baseline_activity = cursor.fetchall()

    # Calculate baseline metrics (using 10-minute windows for focus stability)
    baseline_intensity = None
    baseline_friction = None
    baseline_focus = None

    if baseline_cadence:
        # Calculate average intensity per hour, then convert to per minute
        total_keystrokes = sum(log[1] for log in baseline_cadence)
        baseline_intensity = total_keystrokes / hours_back / 60 if hours_back > 0 else None

        total_backspaces = sum(log[2] for log in baseline_cadence)
        if total_keystrokes > 0:
            baseline_friction = total_backspaces / total_keystrokes

    if baseline_activity and len(baseline_activity) >= 2:
        # Calculate app switches per hour, normalized to 10 minutes
        app_switches = 0
        previous_app = None
        for log in baseline_activity:
            current_app = log[2]
            if previous_app is not None and current_app != previous_app:
                app_switches += 1
            previous_app = current_app

        # Normalize to switches per 10 minutes
        baseline_focus = (app_switches / hours_back) * (10/60) if hours_back > 0 else None

    return {
        'typing_intensity': baseline_intensity,
        'friction_score': baseline_friction,
        'focus_stability': baseline_focus
    }


def compare_current_vs_baseline(
    conn: sqlite3.Connection,
    current_minutes: int = 3
) -> ComparisonMetrics:
    """
    Compare current metrics with available baseline (recent data).

    Args:
        conn: SQLite database connection
        current_minutes: Number of minutes to analyze for current state

    Returns:
        ComparisonMetrics: Comparison results
    """
    baseline_level = get_baseline_level(conn)

    # Get current metrics
    cadence_logs = fetch_cadence_logs(conn, current_minutes)
    activity_logs = fetch_activity_logs(conn, current_minutes)

    current_typing_intensity = compute_typing_intensity(cadence_logs, current_minutes)
    current_friction_score = compute_friction_score(cadence_logs)
    current_focus_stability = compute_focus_stability(activity_logs, current_minutes)

    # print(current_typing_intensity, current_focus_stability, current_friction_score)

    current_values = {
        'typing_intensity': current_typing_intensity,
        'friction_score': current_friction_score,
        'focus_stability': current_focus_stability
    }

    # Get baseline metrics (either recent or None if insufficient data)
    if is_baseline_ready(baseline_level):
        baseline = get_recent_baseline(conn)
    else:
        baseline = {
            'typing_intensity': None,
            'friction_score': None,
            'focus_stability': None
        }

    # Calculate deltas and percent changes (only where both values exist)
    deltas = {}
    percent_changes = {}
    significant_changes = {}

    thresholds = {
        'typing_intensity': 20,
        'friction_score': 0.05,
        'focus_stability': 2.0
    }

    for metric in ['typing_intensity', 'friction_score', 'focus_stability']:
        current = current_values[metric]
        baseline_val = baseline[metric]

        if current is not None and baseline_val is not None:
            delta = current - baseline_val

            if baseline_val != 0:
                percent_change = (delta / baseline_val) * 100
            else:
                percent_change = 100.0 if current != 0 else 0.0

            deltas[f"{metric}_delta"] = delta
            percent_changes[metric] = percent_change
            significant_changes[metric] = abs(delta) > thresholds.get(metric, 0)
        else:
            deltas[f"{metric}_delta"] = None
            percent_changes[metric] = None
            significant_changes[metric] = False

    return ComparisonMetrics(
        typing_intensity_delta=deltas.get('typing_intensity_delta'),
        friction_score_delta=deltas.get('friction_score_delta'),
        focus_stability_delta=deltas.get('focus_stability_delta'),
        current_values=current_values,
        percent_change=percent_changes,
        is_significant_change=significant_changes,
        baseline_metrics=baseline,
        baseline_level=baseline_level
    )


def detect_user_state(
    comparison: ComparisonMetrics,
    activity_logs: Optional[List] = None,
    vibe_logs: Optional[List] = None
) -> UserState:
    """
    Detect user state based on metrics and patterns.

    Args:
        comparison: ComparisonMetrics object
        activity_logs: Recent activity logs (optional)
        vibe_logs: Recent user vibe logs (optional)

    Returns:
        UserState: Detected state with confidence
    """
    # If baseline isn't ready, return observing state

    baseline_level = comparison.baseline_level

    if not is_baseline_ready(baseline_level):
        level_num = int(baseline_level.split("_")[1])
        confidence = 0.1 + (level_num * 0.15)  # Progressive confidence: 0.25 to 0.85

        level_messages = {
            0: ["Just starting to observe your patterns.", "Continue working normally."],
            1: ["Beginning to see your activity patterns.", "A few more hours will help."],
            2: ["Understanding your work rhythms.", "Patterns are becoming clearer."],
            3: ["Good short-term understanding established.", "A day or two more for deeper insights."],
        }

        message = level_messages.get(level_num, ["Building baseline understanding."])

        return UserState(
            state=f"learning_{level_num}",
            confidence=confidence,
            supporting_metrics=comparison.current_values,
            recommendations=message
        )

    current = comparison.current_values

    # Check if we have current metrics
    has_current_metrics = all(
        val is not None
        for val in [current['typing_intensity'], current['friction_score'], current['focus_stability']]
    )

    if not has_current_metrics:
        return UserState(
            state='observing',
            confidence=0.3,
            supporting_metrics=current,
            recommendations=[
                "Insufficient current data for analysis.",
                "Continue using your computer normally."
            ]
        )

    # Only proceed with state detection if baseline is ready and we have deltas
    deltas = {
        'typing_intensity': comparison.typing_intensity_delta,
        'friction_score': comparison.friction_score_delta,
        'focus_stability': comparison.focus_stability_delta
    }

    # Check if we have all deltas for state detection
    has_all_deltas = all(delta is not None for delta in deltas.values())

    if not has_all_deltas:
        # Return normal state with low confidence
        return UserState(
            state='normal',
            confidence=0.4,
            supporting_metrics=current,
            recommendations=[
                "Using your recent baseline as reference.",
                "Continue working as normal for more accurate patterns."
            ]
        )

    # Define state patterns (only used when we have complete data)
    state_patterns = {
        'flow_state': {
            'conditions': [
                current['typing_intensity'] > 80,
                current['friction_score'] < 0.1,
                current['focus_stability'] < 4,
                deltas['typing_intensity'] > 10,
                deltas['friction_score'] < -0.02
            ],
            'weight': 1.0
        },
        'burnout': {
            'conditions': [
                current['typing_intensity'] < 20,
                current['friction_score'] > 0.2,
                current['focus_stability'] > 8,
                deltas['typing_intensity'] < -30,
                deltas['focus_stability'] > 3
            ],
            'weight': 1.0
        },
        'burnout_risk': {
            'conditions': [
                current['typing_intensity'] > 120,
                current['friction_score'] > 0.15,
                deltas['friction_score'] > 0.05,
                comparison.percent_change['typing_intensity'] is not None and comparison.percent_change['typing_intensity'] > 50
            ],
            'weight': 0.8
        },
        'recovery_day': {
            'conditions': [
                current['typing_intensity'] < 40,
                current['focus_stability'] > 6,
                deltas['typing_intensity'] < -20,
                comparison.percent_change['typing_intensity'] is not None and comparison.percent_change['typing_intensity'] < -40
            ],
            'weight': 0.7
        }
    }

    # Calculate scores for each state
    state_scores = {}

    for state, pattern in state_patterns.items():
        score = 0
        conditions_met = 0

        for condition in pattern['conditions']:
            if condition:
                conditions_met += 1

        score = (conditions_met / len(pattern['conditions'])) * pattern['weight']
        state_scores[state] = score

    # Add 'normal' state as default
    normal_score = 1.0 - max(state_scores.values()) if state_scores else 1.0
    state_scores['normal'] = max(normal_score, 0.1)

    # Determine the highest scoring state
    best_state = max(state_scores.items(), key=lambda x: x[1])

    # Generate recommendations
    recommendations = generate_recommendations(best_state[0], comparison, current)

    return UserState(
        state=best_state[0],
        confidence=best_state[1],
        supporting_metrics=current,
        recommendations=recommendations
    )


def generate_recommendations(
    state: str,
    comparison: ComparisonMetrics,
    current_metrics: Dict[str, Optional[float]]
) -> List[str]:
    """
    Generate recommendations based on detected state.
    """
    recommendations = []

    if state == 'observing':
        return [
            "Aureon is still learning your baseline.",
            "Patterns will become clearer with more usage."
        ]

    if state == 'flow_state':
        recommendations.extend([
            "You're in a flow state! Consider tackling challenging tasks.",
            "Your focus and productivity are optimal right now.",
            "Try to maintain this rhythm with regular short breaks."
        ])
    elif state == 'burnout':
        recommendations.extend([
            "Signs of burnout detected. Consider taking a substantial break.",
            "Engage in restorative activities away from the computer.",
            "Review workload distribution and consider delegating tasks."
        ])
    elif state == 'burnout_risk':
        recommendations.extend([
            "High activity with increasing friction suggests burnout risk.",
            "Schedule regular breaks using the Pomodoro technique.",
            "Consider reducing multitasking to improve focus quality."
        ])
    elif state == 'recovery_day':
        recommendations.extend([
            "You're having a lower-activity day, which can be beneficial for recovery.",
            "Focus on planning and lighter administrative tasks.",
            "Use this time for creative thinking rather than intense execution."
        ])
    else:  # normal
        if (comparison.typing_intensity_delta or 0) > 15:
            recommendations.append("You're typing faster than usual. Good momentum!")
        if (comparison.friction_score_delta or 0) > 0.03:
            recommendations.append("Typing friction is higher than average. Consider slowing down slightly.")
        if (comparison.focus_stability_delta or 0) > 2:
            recommendations.append("More app switching than usual. Try focusing on one task at a time.")

    # Add general recommendations if metrics are available
    friction = current_metrics.get('friction_score')
    focus = current_metrics.get('focus_stability')

    if friction is not None and friction > 0.15:
        recommendations.append("High backspace ratio detected. Use text expanders or templates for repetitive typing.")

    if focus is not None and focus > 6:
        recommendations.append("Frequent app switching detected. Consider using focus mode or time blocking.")

    return recommendations[:3] if recommendations else [
        "Continue with your current workflow.",
        "Check back later for more insights."
    ]


def generate_enhanced_insight(
    comparison: ComparisonMetrics,
    user_state: UserState
) -> str:
    """
    Generate enhanced insight with historical comparison and state detection.
    """
    current = comparison.current_values
    baseline_level = comparison.baseline_level

    # Progressive insights messages based on baseline levels
    if user_state.state.startswith("learning_"):
        level_num = int(user_state.state.split("_")[1])
        level_insights = {
            "learning_0": ["Welcome to Aureon! I'm just starting to observe your work patterns.",
                           "Give me a bit more time to understand how you work."],
            "learning_1": ["Starting to see your initial activity patterns.",
                           "A bit more usage will help me understand your workflow better."],
            "learning_2": ["Getting a sense of your work rhythms.",
                           "Patterns are beginning to emerge from your activity."],
            "learning_3": ["Good short-term baseline established.",
                           "I can now compare your current activity to recent patterns.",
                           "A day or two more and I'll have deeper insights."],
            "learning_4": ["Solid baseline forming over the past few days.",
                           "I can now identify meaningful patterns in your productivity."],
            "learning_5": ["Established baseline with good historical context.",
                           "Ready for detailed analysis and pattern recognition."]
        }

        base_insight = level_insights.get(user_state.state, level_insights["learning_0"])

        # Add current observations for higher levels
        if level_num >= 2:
            observations = []
            intensity = current.get('typing_intensity')
            if intensity is not None:
                if intensity > 60:
                    observations.append("active typing")
                elif intensity < 10:
                    observations.append("minimal typing")

            if observations:
                return f"{base_insight[0]} Currently seeing {', '.join(observations)}. {base_insight[1]}"

        return " ".join(base_insight[:2])

        # Check if we have current metrics
    has_current_data = any(val is not None for val in current.values())

    if not has_current_data:
        return "No recent activity detected. Start working to see insights."

    insight_parts = []

    # Current state description (for non-learning states)
    if user_state.state == 'observing':
        insight_parts.append("Aureon is observing your patterns to establish a baseline.")
    elif user_state.state != 'normal':
        insight_parts.append(f"Patterns suggest you're experiencing a {user_state.state.replace('_', ' ')}.")
    else:
        insight_parts.append("Your current patterns are within expected range.")

    # Add descriptive observations about current metrics
    metrics_desc = []

    intensity = current.get('typing_intensity')
    if intensity is not None:
        if intensity > 80:
            metrics_desc.append("high typing activity")
        elif intensity < 20:
            metrics_desc.append("low typing activity")
        else:
            metrics_desc.append("moderate typing")

    friction = current.get('friction_score')
    if friction is not None:
        if friction > 0.15:
            metrics_desc.append("elevated typing friction")
        elif friction < 0.05:
            metrics_desc.append("smooth typing")

    focus = current.get('focus_stability')
    if focus is not None:
        if focus < 3:
            metrics_desc.append("stable focus")
        elif focus > 8:
            metrics_desc.append("frequent app switching")

    if metrics_desc:
        insight_parts.append(f"You're showing {', '.join(metrics_desc)}.")

    # Add comparison insights if we have them
    if is_baseline_ready(baseline_level) and any(comparison.is_significant_change.values()):
        changes = []

        if comparison.is_significant_change.get('typing_intensity', False):
            percent = comparison.percent_change.get('typing_intensity')
            if percent is not None:
                direction = "higher" if percent > 0 else "lower"
                changes.append(f"typing intensity is {direction} by {abs(percent):.0f}%")

        if comparison.is_significant_change.get('friction_score', False):
            percent = comparison.percent_change.get('friction_score')
            if percent is not None:
                direction = "higher" if percent > 0 else "lower"
                changes.append(f"typing friction is {direction} by {abs(percent):.0f}%")

        if changes:
            insight_parts.append(f"Compared to your recent baseline: {', '.join(changes)}.")

    # Add recommendation if available
    if user_state.recommendations:
        insight_parts.append(f"Tip: {user_state.recommendations[0]}")

    return " ".join(insight_parts)

def has_recent_activity(conn, minutes=5):
    cursor = conn.cursor()
    cutoff = time.time() - (minutes * 60)

    cursor.execute("""
        SELECT COUNT(*) FROM activity_logs
        WHERE CAST(timestamp AS REAL) >= ?
    """, (str(cutoff),))
    activity_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM cadence_logs
        WHERE CAST(timestamp AS REAL) >= ?
    """, (str(cutoff),))
    cadence_count = cursor.fetchone()[0]

    return activity_count > 0 and cadence_count > 0



def generate_comprehensive_insight(
    conn: sqlite3.Connection,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None
) -> Dict:
    """
        Generate insight for a given time range.
        If no range provided, defaults to last 3 minutes.
        """
    if start_time is None:
        end_time = end_time or time.time()
        start_time = end_time - (3 * 60)  # last 3 minutes
    elif end_time is None:
        end_time = time.time()

    minutes_window = int((end_time - start_time) / 60)

    """
    Main function to generate comprehensive insight with comparison and state detection.
    """
    # First check if user has been active for N amount of time requested
    if not has_recent_activity(conn, minutes=minutes_window):
        return {
            "insight": "No recent activity detected. Start working to see live insights.",
            "detected_state": {
                "state": "idle",
                "confidence": 0.2,
                "recommendations": ["Begin a task to activate tracking."]
            },
            "current_metrics": {},
            "baseline_level": get_baseline_level(conn),
            "timestamp": time.time()
        }

    # Compare current vs baseline
    comparison = compare_current_vs_baseline(conn, current_minutes=minutes_window)

    # Get activity logs for state detection
    activity_logs = fetch_activity_logs(conn, minutes_window)

    # Detect user state
    user_state = detect_user_state(comparison, activity_logs)

    # Generate enhanced insight
    insight = generate_enhanced_insight(comparison, user_state)


    analysis_payload = {
        "current_metrics": comparison.current_values,
        "baseline_metrics": comparison.baseline_metrics,
        "deltas": {
            'typing_intensity': comparison.typing_intensity_delta,
            'friction_score': comparison.friction_score_delta,
            'focus_stability': comparison.focus_stability_delta
        },
        "state": {
            'state': user_state.state,
            'confidence': user_state.confidence,
            'recommendations': user_state.recommendations
        },
        "baseline_level": comparison.baseline_level
    }


    if USE_LLM:
        try:
            insight = get_insight(analysis_payload, insight)
        except Exception:
            pass
    # Return comprehensive result
    return {
        'current_metrics': comparison.current_values,
        'baseline_level': comparison.baseline_level,
        'baseline_metrics': comparison.baseline_metrics,  # Actually contains baseline metrics
        'comparison': {
            'deltas': {
                'typing_intensity': comparison.typing_intensity_delta,
                'friction_score': comparison.friction_score_delta,
                'focus_stability': comparison.focus_stability_delta
            },
            'percent_changes': comparison.percent_change,
            'significant_changes': comparison.is_significant_change
        },
        'detected_state': {
            'state': user_state.state,
            'confidence': user_state.confidence,
            'recommendations': user_state.recommendations
        },
        'insight': insight,
        'timestamp': time.time()
    }

def get_metrics(start_time: Optional[float] = None, end_time: Optional[float] = None):
    conn = db.get_connection()
    try:
        result = generate_comprehensive_insight(conn, start_time=start_time, end_time=end_time)
        return result
    finally:
        conn.close()



def run():
    conn = db.get_connection()
    end_time = time.time()
    start_time = end_time - (100 * 60)
    result = generate_comprehensive_insight(conn, start_time, end_time)

    print(result)
    print(f"State: {result['detected_state']['state']}")
    print(f"Insight: {result['insight']}")
    print(f"Recommendations: {result['detected_state']['recommendations']}")

if __name__ == "__main__":
    run()