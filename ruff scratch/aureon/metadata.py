"""
Behavioral metadata schema for Aureon (Digital Pulse MVP).

This file defines the core data structures we use to log:
- Tasks the user intends to do
- What actually happened
- Simple "vibe check" / energy reports
- Low-level behavioral signals (e.g., app switching, typing cadence) WITHOUT
  storing raw keystrokes or sensitive content.

The goal is to keep this beginner-friendly while still being structured enough
to evolve into a real system later.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List


class EnergyLevel(int, Enum):
    """Simple 1–5 energy scale reported by the user."""

    VERY_LOW = 1
    LOW = 2
    MEDIUM = 3
    HIGH = 4
    VERY_HIGH = 5


class SessionVibe(str, Enum):
    """How the last block felt to the user."""

    FLOW = "flow"
    GRIND = "grind"
    MIXED = "mixed"
    UNKNOWN = "unknown"


@dataclass
class TaskIntent:
    """
    What the user *planned* to do.

    We keep the description short and local-only.
    """

    id: Optional[int]  # filled when stored in the database
    created_at: datetime
    planned_start: datetime
    planned_duration_minutes: int
    description: str  # e.g. "Deep work on dreaded project", "Quick fix ticket"


@dataclass
class TaskOutcome:
    """
    What *actually* happened for a task.

    Links back to TaskIntent via task_intent_id.
    """

    id: Optional[int]
    task_intent_id: int
    actual_start: datetime
    actual_end: datetime
    completed: bool
    subjective_difficulty: Optional[int] = None  # 1–5, optional
    notes: str = ""  # short, local-only notes


@dataclass
class VibeCheck:
    """
    A simple periodic "vibe check" from the user.

    Example prompts:
    - "Energy level (1–5)?"
    - "Was that a flow state or a grind?"
    """

    id: Optional[int]
    created_at: datetime
    energy: EnergyLevel
    vibe: SessionVibe
    related_task_intent_id: Optional[int] = None


@dataclass
class AppSwitchEvent:
    """
    Abstract representation of app switching without storing app names.

    We only store *categories* (e.g., productivity vs. distraction)
    and counts, not exact window titles or URLs.
    """

    id: Optional[int]
    occurred_at: datetime
    from_category: str  # e.g. "productivity", "communication", "distraction"
    to_category: str


@dataclass
class TypingCadenceSample:
    """
    High-level typing behavior for a short window (e.g., 1 minute).

    We do NOT store the actual text, just rhythm-like stats.
    """

    id: Optional[int]
    captured_at: datetime
    window_seconds: int
    keystrokes: int
    backspaces: int

    @property
    def keys_per_minute(self) -> float:
        if self.window_seconds <= 0:
            return 0.0
        return (self.keystrokes / self.window_seconds) * 60.0

    @property
    def backspace_ratio(self) -> float:
        if self.keystrokes <= 0:
            return 0.0
        return self.backspaces / self.keystrokes


@dataclass
class ProductivitySnapshot:
    """
    A lightweight snapshot Aureon could feed into a local model later.

    This is the "vector-like" representation that can be synced in a
    privacy-preserving way if we ever add that.
    """

    id: Optional[int]
    day: datetime
    circadian_slot: str  # e.g. "morning", "afternoon", "evening", "late_night"
    average_energy: float
    average_backspace_ratio: float
    app_switches_per_hour: float
    completion_rate: float  # fraction of tasks completed in this slot


@dataclass
class DayBaseline:
    """
    Baseline statistics for a single day, used in Phase 1 (Observation).
    """

    date: datetime
    vibe_checks: List[VibeCheck] = field(default_factory=list)
    tasks: List[TaskIntent] = field(default_factory=list)
    outcomes: List[TaskOutcome] = field(default_factory=list)


