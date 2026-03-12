import asyncio
import importlib.util
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Dict
from database.db import get_connection

try:
    from rapidfuzz import fuzz
except ImportError:
    raise ImportError("Install rapidfuzz: pip install rapidfuzz")

try:
    import pyautogui
except ImportError:
    pyautogui = None

# --- Logging -----------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[AUREON] %(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("aureon")

# --- Constants ---------------------------------------------------------------
FUZZ_THRESHOLD = 80
COMMANDS_DIR = Path(__file__).parent / "commands"

# --- System State ------------------------------------------------------------
# NEW: Track current virtual desktop in memory for smart switching.
CURRENT_DESKTOP = 1

# --- Known App Paths (Windows) -----------------------------------------------
# UPDATED: Added discord, telegram, obs, pycharm, notion, edge, firefox, steam.
KNOWN_APPS = {
    "notepad": ["notepad.exe"],
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "vscode": [
        shutil.which("code") or "",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    ],
    "spotify": [
        os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
        shutil.which("spotify") or "",
    ],
    "explorer": ["explorer.exe"],
    "calculator": ["calc.exe"],
    "terminal": ["wt.exe", "cmd.exe"],
    # NEW app definitions
    "discord": [
        os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe"),
        shutil.which("discord") or "",
    ],
    "telegram": [shutil.which("telegram") or ""],
    "obs": [
        r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
        shutil.which("obs64") or "",
    ],
    "pycharm": [
        shutil.which("pycharm64.exe") or "",
        r"C:\Program Files\JetBrains\PyCharm Community Edition\bin\pycharm64.exe",
    ],
    "notion": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Notion\Notion.exe"),
        shutil.which("notion") or "",
    ],
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("msedge") or "",
    ],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        shutil.which("firefox") or "",
    ],
    "steam": [
        r"C:\Program Files (x86)\Steam\steam.exe",
        shutil.which("steam") or "",
    ],
}

# --- Structured Study Content ------------------------------------------------
# NEW: Study topics with per-topic resource files.
STUDY_TOPICS = {
    "maths": {
        "complex_numbers": {
            "paper": "C:/study/maths/p3_complex_numbers_paper.pdf",
            "answers": "C:/study/maths/p3_complex_numbers_answers.pdf",
            "notes": "C:/study/maths/complex_numbers_notes.md",
            "requires_calculator": True,
        },
        "calculus": {
            "paper": "C:/study/maths/calculus_integration_paper.pdf",
            "answers": "C:/study/maths/calculus_integration_answers.pdf",
            "notes": "C:/study/maths/calculus_notes.md",
            "requires_calculator": True,
        },
    },
    "physics": {
        "kinematics": {
            "paper": "C:/study/physics/kinematics_paper.pdf",
            "answers": "C:/study/physics/kinematics_answers.pdf",
            "notes": "C:/study/physics/kinematics_notes.md",
        },
    },
    "chemistry": {
        "organic": {
            "notes": "C:/study/chemistry/organic_synthesis_routes.pdf",
        },
    },
}


def _resolve_app(name: str) -> Optional[str]:
    key = name.lower().strip()
    candidates = KNOWN_APPS.get(key, [shutil.which(key) or key])
    for p in candidates:
        if p and (shutil.which(p) or Path(p).is_file()):
            return p
    return None


# --- Action Types ------------------------------------------------------------
@dataclass
class Action:
    # UPDATED: Added "open_file" action type.
    action_type: str  # "open_app" | "open_file" | "switch_desktop" | "delay" | "keystroke" | "print"
    target: str = ""
    args: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"type": self.action_type, "target": self.target, "args": self.args}

    @classmethod
    def from_dict(cls, d: dict) -> "Action":
        return cls(
            action_type=d.get("type", "print"),
            target=d.get("target", ""),
            args=d.get("args", []),
        )


async def _execute_action(action: Action, step: int, total: int) -> bool:
    global CURRENT_DESKTOP
    tag = f"Step {step}/{total}"
    try:
        if action.action_type == "open_app":
            path = _resolve_app(action.target)
            if not path:
                log.error(f"{tag} - App not found: {action.target}")
                return False
            cmd = [path] + action.args
            log.info(f"{tag} - Opening {action.target} ({path})")
            subprocess.Popen(cmd, shell=False)
            return True

        # NEW: open_file action type.
        elif action.action_type == "open_file":
            file_path = Path(action.target)
            if not file_path.exists():
                log.error(f"{tag} - File not found: {file_path}")
                return False
            log.info(f"{tag} - Opening file: {file_path}")
            os.startfile(file_path)
            return True

        # UPDATED: Smart desktop switching with memory.
        elif action.action_type == "switch_desktop":
            try:
                desktop_num = int(action.target)
            except (ValueError, TypeError):
                log.error(f"{tag} - Invalid desktop number: {action.target}")
                return False

            log.info(f"{tag} - Switching to desktop {desktop_num} from {CURRENT_DESKTOP}")
            if pyautogui is None:
                log.warning("pyautogui not installed - desktop switch skipped")
                return False
            if desktop_num == CURRENT_DESKTOP:
                log.info(f"{tag} - Already on desktop {desktop_num}, no action taken.")
                return True

            direction = desktop_num - CURRENT_DESKTOP
            key = "right" if direction > 0 else "left"
            for _ in range(abs(direction)):
                pyautogui.hotkey("win", "ctrl", key)
                await asyncio.sleep(0.3)
            CURRENT_DESKTOP = desktop_num
            return True

        elif action.action_type == "delay":
            seconds = float(action.target) if action.target else 1.0
            log.info(f"{tag} - Waiting {seconds}s")
            await asyncio.sleep(seconds)
            return True

        elif action.action_type == "keystroke":
            if pyautogui is None:
                log.warning("pyautogui not installed - keystroke skipped")
                return False
            keys = action.target.split("+")
            log.info(f"{tag} - Pressing {action.target}")
            pyautogui.hotkey(*keys)
            return True

        elif action.action_type == "print":
            log.info(f"{tag} - {action.target}")
            return True

        else:
            log.warning(f"{tag} - Unknown action type: {action.action_type}")
            return False

    except Exception as e:
        log.error(f"{tag} - Failed: {e}")
        return False


# --- Command -----------------------------------------------------------------
@dataclass
class Command:
    name: str
    triggers: list[str]
    actions: list[Action]
    requires_confirmation: bool = False
    source: str = "built-in"

    async def execute(self, extra_args: Optional[dict[str, Any]] = None):
        log.info(f">> Executing command: {self.name} ({len(self.actions)} steps)")
        start = time.perf_counter()

        if self.requires_confirmation:
            answer = input(f"[AUREON] Run '{self.name}'? (y/n): ").strip().lower()
            if answer != "y":
                log.info("Command cancelled by user.")
                return

        results = []
        for i, action in enumerate(self.actions, 1):
            ok = await _execute_action(action, i, len(self.actions))
            results.append(ok)
            if not ok:
                log.warning(f"Action {i} failed - continuing...")

        elapsed = time.perf_counter() - start
        success = sum(results)
        log.info(
            f"Done: {self.name} - {success}/{len(results)} succeeded in {elapsed:.2f}s"
        )

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "triggers": self.triggers,
            "actions": [a.to_dict() for a in self.actions],
            "requires_confirmation": self.requires_confirmation,
        }


# --- Command Router ----------------------------------------------------------
class CommandRouter:
    def __init__(self):
        self.commands: Dict[str, Command] = {}

    def _load_from_db(self):
        conn = get_connection()
        cursor = conn.cursor()

        rows = cursor.execute(
            "SELECT name, triggers, actions, requires_confirmation, source FROM user_commands"
        ).fetchall()

        loaded_count = 0

        for name, triggers_json, actions_json, confirm, source in rows:

            if name in self.commands:
                continue

            triggers = json.loads(triggers_json)
            actions = [Action.from_dict(a) for a in json.loads(actions_json)]

            cmd = Command(
                name=name,
                triggers=triggers,
                actions=actions,
                requires_confirmation=bool(confirm),
                source=source or "db",
            )

            self.commands[cmd.name] = cmd
            loaded_count += 1

        conn.close()

        if loaded_count > 0:
            log.info(f"Loaded {loaded_count} command(s) from DB")

    def save_command_to_db(self, cmd: Command):

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT OR REPLACE INTO user_commands
            (name, triggers, actions, requires_confirmation, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                cmd.name,
                json.dumps(cmd.triggers),
                json.dumps([a.to_dict() for a in cmd.actions]),
                int(cmd.requires_confirmation),
                cmd.source,
                time.time()
            ),
        )

        conn.commit()
        conn.close()

        log.info(f"Saved command '{cmd.name}' to aureon.db")

    def register(self, cmd: Command):
        if cmd.name in self.commands:
            log.warning(f"Overwriting existing command: {cmd.name}")
        self.commands[cmd.name] = cmd
        log.info(f"Registered command: {cmd.name} (source: {cmd.source}, triggers: {cmd.triggers})")

    # NEW: External command loading from a directory of .py files.
    def load_external_commands(self, directory: Path = COMMANDS_DIR):
        """Dynamically load commands from Python files in a directory."""
        if not directory.is_dir():
            log.info(f"Commands directory not found, skipping: {directory}")
            return

        count = 0
        for py_file in directory.glob("*.py"):
            if py_file.stem == "__init__":
                continue
            module_name = f"commands.{py_file.stem}"
            try:
                spec = importlib.util.spec_from_file_location(module_name, py_file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    log.info(f"Loaded external command module: {py_file.name}")
                    count += 1
                else:
                    log.error(f"Could not create spec for module: {py_file.name}")
            except Exception as e:
                log.error(f"Failed to load external command module {py_file.name}: {e}")

        if count > 0:
            log.info(f"Processed {count} external command module(s).")

    def load_all(self):
        self.commands.clear()
        # 1. Built-in commands
        self.register_builtin_commands()
        # 2. External command files
        self.load_external_commands()
        # 3. Database commands (highest precedence)
        self._load_from_db()
        # 4. Auto-generated study commands
        self.generate_study_commands()

    # -- Matching -------------------------------------------------------------
    def match(self, user_input: str) -> Optional[Command]:
        user_input = user_input.lower().strip()
        best_cmd, best_score = None, 0
        for cmd in self.commands.values():
            for trigger in cmd.triggers:
                score = fuzz.ratio(user_input, trigger.lower())
                partial = fuzz.partial_ratio(user_input, trigger.lower())
                combined = max(score, partial)
                if combined > best_score:
                    best_score = combined
                    best_cmd = cmd
        if best_score >= FUZZ_THRESHOLD:
            log.info(f"Matched '{user_input}' -> {best_cmd.name} (score: {best_score})")
            return best_cmd
        return None

    # -- Natural Language and Dynamic Command Generation ----------------------
    async def handle_dynamic_command(self, user_input: str) -> bool:
        """Parse NL patterns and dynamically create and execute commands."""
        user_input_lower = user_input.lower().strip()

        # Pattern: study <subject> <topic>
        m = re.match(r"study (\w+)\s+([\w\s]+)", user_input_lower, re.I)
        if m:
            subject, topic_query = m.group(1), m.group(2).strip()
            cmd = create_study_command(subject, topic_query)
            if cmd:
                await cmd.execute()
                return True

        # Pattern: go to / switch to / open desktop <number>
        m = re.match(r"(?:go to|switch to|open) desktop (\d+)", user_input_lower, re.I)
        if m:
            desktop_num = m.group(1)
            action = Action("switch_desktop", desktop_num)
            cmd = Command(
                name=f"goto_desktop_{desktop_num}",
                triggers=[],
                actions=[action],
                source="dynamic",
            )
            await cmd.execute()
            return True

        # Pattern: open <url> in chrome
        m = re.match(r"open (https?://\S+) in chrome", user_input_lower, re.I)
        if m:
            url = m.group(1)
            actions = [
                Action("print", f"Opening {url} in Chrome"),
                Action("open_app", "chrome", [url]),
            ]
            cmd = Command(
                name=f"open_url_{hash(url)}",
                triggers=[user_input],
                actions=actions,
                source="dynamic",
            )
            _router.register(cmd)
            _router.save_command_to_db(cmd)
            await cmd.execute()
            return True

        # Pattern: play <song> on spotify
        m = re.match(r"play (.+) on spotify", user_input_lower, re.I)
        if m:
            song = m.group(1)
            actions = [
                Action("print", f"Playing '{song}' on Spotify"),
                Action("open_app", "spotify", [song]),
            ]
            cmd = Command(
                name=f"play_{song.replace(' ', '_')}",
                triggers=[user_input],
                actions=actions,
                source="dynamic",
            )
            _router.register(cmd)
            _router.save_command_to_db(cmd)
            await cmd.execute()
            return True

        return False

    def generate_study_commands(self):
        """Auto-generate 'study <subject>' and '<subject> mode' commands."""
        for subject in STUDY_TOPICS:
            study_actions = [
                Action("print", f"Opening general study materials for {subject.title()}..."),
                Action("switch_desktop", "4"),
                Action("open_app", "vscode"),
                Action("open_app", "chrome"),
            ]
            cmd = Command(
                name=f"study_{subject}",
                triggers=[f"study {subject}", f"{subject} mode"],
                actions=study_actions,
                source="generated",
            )
            # Register and persist
            self.register(cmd)
            self.save_command_to_db(cmd)

    async def execute_input(self, user_input: str, extra_args: Optional[dict] = None):
        # 1. Try fuzzy match against registered commands
        cmd = self.match(user_input)
        if cmd:
            await cmd.execute(extra_args)
            return

        # 2. Try dynamic NL pattern matching
        handled = await self.handle_dynamic_command(user_input)
        if handled:
            return

        log.warning(f"Unknown command: {user_input}")

    def register_builtin_commands(self):
        builtins = [
            Command("open_notepad", ["open notepad", "launch notepad", "notepad"],
                    [Action("open_app", "notepad")]),
            Command("open_chrome", ["open chrome", "launch chrome", "open browser"],
                    [Action("open_app", "chrome")]),
            Command("open_vscode", ["open vscode", "open vs code", "launch code editor"],
                    [Action("open_app", "vscode")]),
            Command("open_spotify", ["open spotify", "launch spotify", "play music"],
                    [Action("open_app", "spotify")]),
            Command("open_calculator", ["open calculator", "calculator", "calc"],
                    [Action("open_app", "calculator")]),
            Command("open_terminal", ["open terminal", "launch terminal", "command prompt"],
                    [Action("open_app", "terminal")]),
        ]
        for cmd in builtins:
            self.register(cmd)


# --- Global Router Instance --------------------------------------------------
_router = CommandRouter()


# --- Command Creation Helpers ------------------------------------------------

def create_command(
    name: str,
    triggers: list[str],
    actions: list[dict],
    requires_confirmation: bool = False,
    source: str = "user",
    save: bool = True,
) -> Command:
    """
    Helper to programmatically create, register, and persist a command.

    Example:
        create_command(
            name="math_mode",
            triggers=["math mode", "study maths"],
            actions=[
                {"type": "switch_desktop", "target": "4"},
                {"type": "open_app", "target": "vscode"},
                {"type": "open_app", "target": "chrome", "args": ["https://classroom.google.com"]},
                {"type": "open_app", "target": "spotify"},
            ],
        )
    """
    if not name or not triggers:
        raise ValueError("Command 'name' and 'triggers' cannot be empty.")

    action_objs = [Action.from_dict(a) for a in actions]
    cmd = Command(
        name=name,
        triggers=triggers,
        actions=action_objs,
        requires_confirmation=requires_confirmation,
        source=source,
    )
    _router.register(cmd)
    if save:
        _router.save_command_to_db(cmd)
    return cmd


def create_study_command(subject: str, topic_query: str) -> Optional[Command]:
    """
    Build a study command dynamically from the STUDY_TOPICS structure.

    Example:
        create_study_command("maths", "complex numbers")
    """
    subject_data = STUDY_TOPICS.get(subject.lower())
    if not subject_data:
        log.error(f"Study subject not found: {subject}")
        return None

    # Fuzzy-match the topic name
    best_topic, best_score = None, 0
    for topic_name in subject_data:
        score = fuzz.ratio(topic_query.lower(), topic_name.replace("_", " "))
        if score > best_score:
            best_score = score
            best_topic = topic_name

    if not best_topic or best_score < 70:
        log.error(f"Study topic '{topic_query}' not found for subject '{subject}'.")
        return None

    topic_data = subject_data[best_topic]
    log.info(f"Found study topic: '{best_topic}' for subject '{subject}'")

    actions = [
        Action("print", f"Preparing study session: {subject.title()} / {best_topic.replace('_', ' ').title()}"),
        Action("switch_desktop", "4"),
        Action("delay", "0.5"),
        Action("open_app", "vscode"),
    ]

    # Add actions for each available resource file
    if "notes" in topic_data:
        actions.append(Action("open_file", topic_data["notes"]))
    if "paper" in topic_data:
        actions.append(Action("open_file", topic_data["paper"]))
    if "answers" in topic_data:
        actions.append(Action("open_file", topic_data["answers"]))
    if topic_data.get("requires_calculator"):
        actions.append(Action("open_app", "calculator"))

    cmd_name = f"study_{subject}_{best_topic}"
    cmd = Command(
        name=cmd_name,
        triggers=[f"study {subject} {best_topic.replace('_', ' ')}"],
        actions=actions,
        source="dynamic",
    )
    # Persist to database
    _router.register(cmd)
    _router.save_command_to_db(cmd)
    return cmd


# --- Legacy Compatibility Wrappers -------------------------------------------

def execute_input_safe(text: str) -> bool:
    """
    Safe wrapper so external systems (FastAPI, background threads)
    can trigger commands without worrying about asyncio loops.
    """

    if not text:
        return False

    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_router.execute_input(text))
        return True

    except RuntimeError:
        asyncio.run(_router.execute_input(text))
        return True

def match_command(user_input: str) -> Optional[Command]:
    """Compatibility wrapper for older Aureon pipeline."""
    return _router.match(user_input)


def execute_command(cmd: Command, text: str | None = None):
    """Execute a matched command."""
    if cmd is None:
        return False
    try:
        asyncio.run(cmd.execute())
        return True
    except RuntimeError:
        loop = asyncio.get_event_loop()
        loop.create_task(cmd.execute())
        return True


# Deprecated, use create_command instead.
def add_command(name: str, triggers: list[str], actions: list[dict]):
    log.warning("`add_command` is deprecated. Use `create_command` instead.")
    return create_command(name, triggers, actions)


# --- Initialization ----------------------------------------------------------
_router.load_all()


# --- Test Harness ------------------------------------------------------------
if __name__ == "__main__":
    # Ensure commands directory exists for external modules
    COMMANDS_DIR.mkdir(exist_ok=True)

    # Example: create a command via the helper
    create_command(
        name="math_mode",
        triggers=["math mode", "study maths"],
        actions=[
            {"type": "switch_desktop", "target": "4"},
            {"type": "open_app", "target": "vscode"},
            {"type": "open_app", "target": "chrome", "args": ["https://classroom.google.com"]},
            {"type": "open_app", "target": "spotify"},
        ],
        source="runtime",
    )

    # Example: multi-app dev mode
    create_command(
        name="dev_mode",
        triggers=["dev mode", "start dev session"],
        actions=[
            {"type": "print", "target": "Starting Development Mode..."},
            {"type": "switch_desktop", "target": "2"},
            {"type": "open_app", "target": "vscode"},
            {"type": "open_app", "target": "pycharm"},
            {"type": "open_app", "target": "terminal"},
            {"type": "open_app", "target": "chrome", "args": ["https://github.com"]},
            {"type": "print", "target": "Dev Mode is active."},
        ],
        requires_confirmation=True,
        source="runtime",
    )

    print("\n" + "=" * 60)
    print("  AUREON Command Router - Test Harness")
    print("=" * 60)
    print(f"  Loaded {len(_router.commands)} commands from all sources.\n")
    for cmd in sorted(_router.commands.values(), key=lambda c: c.name):
        print(f"  * {cmd.name:25s} (source: {cmd.source:10s}) triggers={cmd.triggers}")
    print("\n" + "=" * 60)
    print("Try commands like:")
    print("  - dev mode")
    print("  - math mode")
    print("  - study maths complex numbers")
    print("  - go to desktop 3")
    print("  - open https://google.com in chrome")
    print("  - quit / exit")

    while True:
        try:
            user_input = input("\n[YOU] > ").strip()
            if not user_input or user_input.lower() in ("quit", "exit"):
                print("[AUREON] Goodbye!")
                break
            asyncio.run(_router.execute_input(user_input))
        except KeyboardInterrupt:
            print("\n[AUREON] Interrupted. Goodbye!")
            break
