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
from typing import Any, Optional, Dict, List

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
DB_PATH = Path(__file__).parent / "aureon_commands.db"
COMMANDS_DIR = Path(__file__).parent / "commands"

# --- System State ------------------------------------------------------------
# Track current virtual desktop in memory for smart switching.
CURRENT_DESKTOP = 1

# --- Known App Paths (Windows) -----------------------------------------------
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
    "word": [
        r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
        shutil.which("winword") or "",
    ],
    "excel": [
        r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
        shutil.which("excel") or "",
    ],
    "powerpoint": [
        r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
        shutil.which("powerpnt") or "",
    ],
    "vlc": [
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        shutil.which("vlc") or "",
    ],
    "gimp": [
        r"C:\Program Files\GIMP 2\bin\gimp-2.10.exe",
        shutil.which("gimp") or "",
    ],
    "blender": [
        r"C:\Program Files\Blender Foundation\Blender\blender.exe",
        shutil.which("blender") or "",
    ],
    "audacity": [
        r"C:\Program Files\Audacity\audacity.exe",
        shutil.which("audacity") or "",
    ],
    "postman": [
        os.path.expandvars(r"%LOCALAPPDATA%\Postman\Postman.exe"),
        shutil.which("postman") or "",
    ],
    "slack": [
        os.path.expandvars(r"%LOCALAPPDATA%\slack\slack.exe"),
        shutil.which("slack") or "",
    ],
    "zoom": [
        os.path.expandvars(r"%APPDATA%\Zoom\bin\Zoom.exe"),
        shutil.which("zoom") or "",
    ],
    "paint": ["mspaint.exe"],
    "snipping_tool": ["SnippingTool.exe"],
    "task_manager": ["taskmgr.exe"],
    "control_panel": ["control.exe"],
    "settings": ["ms-settings:"],
    "file_explorer": ["explorer.exe"],
    "powershell": ["powershell.exe"],
    "git_bash": [
        r"C:\Program Files\Git\git-bash.exe",
        shutil.which("git-bash") or "",
    ],
}

# --- Structured Study Content ------------------------------------------------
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
        "algebra": {
            "paper": "C:/study/maths/algebra_paper.pdf",
            "answers": "C:/study/maths/algebra_answers.pdf",
            "notes": "C:/study/maths/algebra_notes.md",
        },
        "trigonometry": {
            "paper": "C:/study/maths/trigonometry_paper.pdf",
            "answers": "C:/study/maths/trigonometry_answers.pdf",
            "notes": "C:/study/maths/trigonometry_notes.md",
            "requires_calculator": True,
        },
        "statistics": {
            "paper": "C:/study/maths/statistics_paper.pdf",
            "answers": "C:/study/maths/statistics_answers.pdf",
            "notes": "C:/study/maths/statistics_notes.md",
            "requires_calculator": True,
        },
        "vectors": {
            "paper": "C:/study/maths/vectors_paper.pdf",
            "answers": "C:/study/maths/vectors_answers.pdf",
            "notes": "C:/study/maths/vectors_notes.md",
        },
    },
    "physics": {
        "kinematics": {
            "paper": "C:/study/physics/kinematics_paper.pdf",
            "answers": "C:/study/physics/kinematics_answers.pdf",
            "notes": "C:/study/physics/kinematics_notes.md",
        },
        "electromagnetism": {
            "paper": "C:/study/physics/electromagnetism_paper.pdf",
            "answers": "C:/study/physics/electromagnetism_answers.pdf",
            "notes": "C:/study/physics/electromagnetism_notes.md",
        },
        "waves": {
            "paper": "C:/study/physics/waves_paper.pdf",
            "answers": "C:/study/physics/waves_answers.pdf",
            "notes": "C:/study/physics/waves_notes.md",
        },
        "thermodynamics": {
            "paper": "C:/study/physics/thermodynamics_paper.pdf",
            "answers": "C:/study/physics/thermodynamics_answers.pdf",
            "notes": "C:/study/physics/thermodynamics_notes.md",
            "requires_calculator": True,
        },
    },
    "chemistry": {
        "organic": {
            "notes": "C:/study/chemistry/organic_synthesis_routes.pdf",
        },
        "inorganic": {
            "notes": "C:/study/chemistry/inorganic_notes.pdf",
            "paper": "C:/study/chemistry/inorganic_paper.pdf",
            "answers": "C:/study/chemistry/inorganic_answers.pdf",
        },
        "physical": {
            "notes": "C:/study/chemistry/physical_chemistry_notes.pdf",
            "paper": "C:/study/chemistry/physical_chemistry_paper.pdf",
            "answers": "C:/study/chemistry/physical_chemistry_answers.pdf",
            "requires_calculator": True,
        },
    },
    "computer_science": {
        "algorithms": {
            "notes": "C:/study/cs/algorithms_notes.md",
            "paper": "C:/study/cs/algorithms_paper.pdf",
            "answers": "C:/study/cs/algorithms_answers.pdf",
        },
        "data_structures": {
            "notes": "C:/study/cs/data_structures_notes.md",
        },
        "networking": {
            "notes": "C:/study/cs/networking_notes.md",
            "paper": "C:/study/cs/networking_paper.pdf",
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

        elif action.action_type == "open_file":
            file_path = Path(action.target)
            if not file_path.exists():
                log.error(f"{tag} - File not found: {file_path}")
                return False
            log.info(f"{tag} - Opening file: {file_path}")
            os.startfile(file_path)
            return True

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
    category: str = "general"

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
            "category": self.category,
        }


# --- Trigger Index -----------------------------------------------------------
# SCALABILITY: O(1) exact-match lookup before falling back to O(n) fuzzy search.
# This lets the router handle hundreds of commands without degrading match speed.
class TriggerIndex:
    """Fast lookup index mapping normalized trigger strings to command names."""

    def __init__(self):
        self._index: Dict[str, str] = {}

    def add(self, command_name: str, triggers: list[str]):
        for t in triggers:
            self._index[t.lower().strip()] = command_name

    def remove(self, command_name: str):
        self._index = {k: v for k, v in self._index.items() if v != command_name}

    def clear(self):
        self._index.clear()

    def exact_match(self, user_input: str) -> Optional[str]:
        return self._index.get(user_input.lower().strip())

    @property
    def size(self) -> int:
        return len(self._index)


# --- Command Router ----------------------------------------------------------
class CommandRouter:
    """
    Scalable command router.

    Scaling strategy:
    1. Exact-match via TriggerIndex (O(1)) is tried first.
    2. Fuzzy matching (O(n * t)) runs only when exact match fails.
    3. Commands stored in a dict keyed by name for O(1) registration/lookup.
    4. Batch DB writes reduce I/O when registering many commands at once.
    5. External modules allow splitting commands across files to keep things organized.

    To add 100+ commands without performance issues:
    - Use register_batch() or create_commands_batch() for bulk loading.
    - Organize commands by category (apps, study, dev, entertainment).
    - Use external modules (commands/*.py) to keep aureon.py clean.
    """

    def __init__(self, db_path: Path = DB_PATH):
        self.commands: Dict[str, Command] = {}
        self._trigger_index = TriggerIndex()
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    triggers TEXT NOT NULL,
                    actions TEXT NOT NULL,
                    requires_confirmation INTEGER DEFAULT 0,
                    source TEXT DEFAULT 'user',
                    created_at TEXT DEFAULT (datetime('now'))
                )
            """)
            conn.commit()

    def _load_from_db(self):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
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
            self._trigger_index.add(cmd.name, cmd.triggers)
            loaded_count += 1
        if loaded_count > 0:
            log.info(f"Loaded {loaded_count} command(s) from DB")

    def save_command_to_db(self, cmd: Command):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO user_commands "
                "(name, triggers, actions, requires_confirmation, source) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    cmd.name,
                    json.dumps(cmd.triggers),
                    json.dumps([a.to_dict() for a in cmd.actions]),
                    int(cmd.requires_confirmation),
                    cmd.source,
                ),
            )
            conn.commit()
        log.info(f"Saved/updated command '{cmd.name}' to database.")

    def save_commands_batch(self, commands: List[Command]):
        """
        Persist multiple commands in a single DB transaction.
        Use this when registering many commands at once to minimize I/O.
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO user_commands "
                "(name, triggers, actions, requires_confirmation, source) "
                "VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        cmd.name,
                        json.dumps(cmd.triggers),
                        json.dumps([a.to_dict() for a in cmd.actions]),
                        int(cmd.requires_confirmation),
                        cmd.source,
                    )
                    for cmd in commands
                ],
            )
            conn.commit()
        log.info(f"Batch-saved {len(commands)} command(s) to database.")

    def register(self, cmd: Command):
        if cmd.name in self.commands:
            # Remove old triggers from index before overwriting
            self._trigger_index.remove(cmd.name)
        self.commands[cmd.name] = cmd
        self._trigger_index.add(cmd.name, cmd.triggers)
        log.info(f"Registered command: {cmd.name} (source: {cmd.source}, triggers: {cmd.triggers})")

    def register_batch(self, commands: List[Command], persist: bool = True):
        """
        Register and optionally persist many commands at once.

        Example:
            router.register_batch([
                Command("open_slack", ["open slack"], [Action("open_app", "slack")]),
                Command("open_zoom", ["open zoom"], [Action("open_app", "zoom")]),
            ])
        """
        for cmd in commands:
            if cmd.name in self.commands:
                self._trigger_index.remove(cmd.name)
            self.commands[cmd.name] = cmd
            self._trigger_index.add(cmd.name, cmd.triggers)
        log.info(f"Batch-registered {len(commands)} command(s)")
        if persist:
            self.save_commands_batch(commands)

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
        self._trigger_index.clear()
        # 1. Built-in commands (50+)
        self.register_builtin_commands()
        # 2. External command files
        self.load_external_commands()
        # 3. Database commands (highest precedence)
        self._load_from_db()
        # 4. Auto-generated study commands
        self.generate_study_commands()
        log.info(
            f"Router ready: {len(self.commands)} commands, "
            f"{self._trigger_index.size} indexed triggers"
        )

    # -- Matching -------------------------------------------------------------
    def match(self, user_input: str) -> Optional[Command]:
        """
        Two-phase matching for scalability:
        Phase 1 - O(1) exact match via trigger index.
        Phase 2 - O(n*t) fuzzy match only if exact match fails.
        """
        normalized = user_input.lower().strip()

        # Phase 1: Exact match (fast path)
        exact_name = self._trigger_index.exact_match(normalized)
        if exact_name and exact_name in self.commands:
            cmd = self.commands[exact_name]
            log.info(f"Exact match '{normalized}' -> {cmd.name}")
            return cmd

        # Phase 2: Fuzzy match (slower, but thorough)
        best_cmd, best_score = None, 0
        for cmd in self.commands.values():
            for trigger in cmd.triggers:
                score = fuzz.ratio(normalized, trigger.lower())
                partial = fuzz.partial_ratio(normalized, trigger.lower())
                combined = (score * 0.7) + (partial * 0.3)
                if combined > best_score:
                    best_score = combined
                    best_cmd = cmd
        if best_score >= FUZZ_THRESHOLD:
            log.info(f"Matched '{normalized}' -> {best_cmd.name} (score: {best_score})")
            return best_cmd
        return None

    def find_by_category(self, category: str) -> List[Command]:
        """List all commands in a category. Useful for help/discovery."""
        return [c for c in self.commands.values() if c.category == category]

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

        # Pattern: open <app>
        m = re.match(r"open (\w+)", user_input_lower, re.I)
        if m:
            app = m.group(1)
            if app.lower() in KNOWN_APPS:
                actions = [Action("open_app", app)]
                cmd = Command(
                    name=f"dynamic_open_{app}",
                    triggers=[],
                    actions=actions,
                    source="dynamic",
                )
                await cmd.execute()
                return True

        return False

    def generate_study_commands(self):
        """Auto-generate 'study <subject>' and '<subject> mode' commands."""
        generated = []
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
                category="study",
            )
            self.commands[cmd.name] = cmd
            self._trigger_index.add(cmd.name, cmd.triggers)
            generated.append(cmd)
        if generated:
            self.save_commands_batch(generated)

    async def execute_input(self, user_input: str, extra_args: Optional[dict] = None) -> bool:

        cmd = self.match(user_input)
        if cmd:
            await cmd.execute(extra_args)
            return True
        handled = await self.handle_dynamic_command(user_input)
        if handled:
            return True
        log.warning(f"Unknown command: {user_input}")
        return False

    def register_builtin_commands(self):
        """
        Register 50+ built-in commands organized by category.
        Each command is only held in memory (not DB) unless explicitly saved.
        Categories: apps, navigation, study, dev, media, productivity, system, entertainment
        """
        builtins: List[Command] = []

        # ---- App Launchers (one per known app) ----
        app_commands = {
            "notepad": ["open notepad", "launch notepad", "notepad"],
            "chrome": ["open chrome", "launch chrome", "open browser", "browser"],
            "vscode": ["open vscode", "open vs code", "launch code editor", "code editor"],
            "spotify": ["open spotify", "launch spotify", "play music", "music player"],
            "calculator": ["open calculator", "calculator", "calc"],
            "terminal": ["open terminal", "launch terminal", "command prompt", "cmd"],
            "discord": ["open discord", "launch discord", "discord"],
            "telegram": ["open telegram", "launch telegram", "telegram"],
            "obs": ["open obs", "launch obs", "obs studio", "screen recorder"],
            "pycharm": ["open pycharm", "launch pycharm", "pycharm"],
            "notion": ["open notion", "launch notion", "notion"],
            "edge": ["open edge", "launch edge", "microsoft edge"],
            "firefox": ["open firefox", "launch firefox", "firefox"],
            "steam": ["open steam", "launch steam", "steam"],
            "word": ["open word", "launch word", "microsoft word"],
            "excel": ["open excel", "launch excel", "microsoft excel", "spreadsheet"],
            "powerpoint": ["open powerpoint", "launch powerpoint", "presentations"],
            "vlc": ["open vlc", "launch vlc", "vlc player", "video player"],
            "gimp": ["open gimp", "launch gimp", "image editor"],
            "blender": ["open blender", "launch blender", "3d editor"],
            "audacity": ["open audacity", "launch audacity", "audio editor"],
            "postman": ["open postman", "launch postman", "api tester"],
            "slack": ["open slack", "launch slack", "slack"],
            "zoom": ["open zoom", "launch zoom", "zoom meeting"],
            "paint": ["open paint", "launch paint", "ms paint"],
            "explorer": ["open file explorer", "file explorer", "explorer"],
            "powershell": ["open powershell", "launch powershell", "powershell"],
            "git_bash": ["open git bash", "launch git bash", "git bash"],
        }
        for app_key, triggers in app_commands.items():
            builtins.append(
                Command(
                    name=f"open_{app_key}",
                    triggers=triggers,
                    actions=[Action("open_app", app_key)],
                    category="apps",
                )
            )

        # ---- Desktop Navigation ----
        for i in range(1, 11):
            builtins.append(
                Command(
                    name=f"desktop_{i}",
                    triggers=[f"desktop {i}", f"go to desktop {i}", f"switch to desktop {i}"],
                    actions=[Action("switch_desktop", str(i))],
                    category="navigation",
                )
            )

        # ---- Multi-step Workflow Commands ----
        builtins.append(Command(
            name="dev_mode",
            triggers=["dev mode", "start dev session", "development mode", "coding mode"],
            actions=[
                Action("print", "Starting Development Mode..."),
                Action("switch_desktop", "2"),
                Action("delay", "0.5"),
                Action("open_app", "vscode"),
                Action("delay", "0.5"),
                Action("open_app", "terminal"),
                Action("open_app", "chrome", ["https://github.com"]),
                Action("print", "Dev Mode is active."),
            ],
            requires_confirmation=True,
            category="dev",
        ))

        builtins.append(Command(
            name="work_mode",
            triggers=["work mode", "start work mode", "work session", "office mode"],
            actions=[
                Action("print", "Starting Work Mode..."),
                Action("switch_desktop", "3"),
                Action("delay", "0.5"),
                Action("open_app", "vscode"),
                Action("open_app", "chrome", ["https://github.com"]),
                Action("open_app", "terminal"),
                Action("open_app", "slack"),
                Action("print", "Work Mode activated."),
            ],
            requires_confirmation=True,
            category="dev",
        ))

        builtins.append(Command(
            name="study_mode",
            triggers=["start study mode", "study mode", "study session", "open study mode"],
            actions=[
                Action("print", "Starting Study Mode..."),
                Action("switch_desktop", "4"),
                Action("delay", "0.5"),
                Action("open_app", "vscode"),
                Action("open_app", "chrome", ["https://classroom.google.com"]),
                Action("open_app", "spotify"),
                Action("print", "Study Mode activated - focus time!"),
            ],
            requires_confirmation=True,
            category="study",
        ))

        builtins.append(Command(
            name="meeting_mode",
            triggers=["meeting mode", "start meeting", "join meeting", "meeting time"],
            actions=[
                Action("print", "Preparing for meeting..."),
                Action("open_app", "zoom"),
                Action("open_app", "notion"),
                Action("print", "Meeting mode ready."),
            ],
            category="productivity",
        ))

        builtins.append(Command(
            name="creative_mode",
            triggers=["creative mode", "design mode", "art mode"],
            actions=[
                Action("print", "Starting Creative Mode..."),
                Action("switch_desktop", "5"),
                Action("open_app", "gimp"),
                Action("open_app", "blender"),
                Action("open_app", "spotify"),
                Action("print", "Creative Mode activated."),
            ],
            requires_confirmation=True,
            category="entertainment",
        ))

        builtins.append(Command(
            name="gaming_mode",
            triggers=["gaming mode", "game time", "lets game", "play games"],
            actions=[
                Action("print", "Starting Gaming Mode..."),
                Action("switch_desktop", "6"),
                Action("open_app", "steam"),
                Action("open_app", "discord"),
                Action("print", "Gaming Mode activated. Have fun!"),
            ],
            category="entertainment",
        ))

        builtins.append(Command(
            name="music_production",
            triggers=["music production", "make music", "music studio", "audio production"],
            actions=[
                Action("print", "Starting Music Production Mode..."),
                Action("switch_desktop", "7"),
                Action("open_app", "audacity"),
                Action("open_app", "spotify"),
                Action("print", "Music production setup ready."),
            ],
            category="entertainment",
        ))

        builtins.append(Command(
            name="research_mode",
            triggers=["research mode", "start research", "research session"],
            actions=[
                Action("print", "Starting Research Mode..."),
                Action("switch_desktop", "3"),
                Action("open_app", "chrome"),
                Action("open_app", "notion"),
                Action("open_app", "vscode"),
                Action("print", "Research Mode activated."),
            ],
            category="productivity",
        ))

        builtins.append(Command(
            name="close_everything",
            triggers=["close everything", "clean desktop", "reset workspace"],
            actions=[
                Action("print", "Returning to desktop 1..."),
                Action("switch_desktop", "1"),
                Action("print", "Workspace reset."),
            ],
            requires_confirmation=True,
            category="system",
        ))

        builtins.append(Command(
            name="writing_mode",
            triggers=["writing mode", "write mode", "start writing"],
            actions=[
                Action("print", "Starting Writing Mode..."),
                Action("switch_desktop", "2"),
                Action("open_app", "word"),
                Action("open_app", "spotify"),
                Action("print", "Writing Mode activated. Focus and write."),
            ],
            category="productivity",
        ))

        builtins.append(Command(
            name="presentation_mode",
            triggers=["presentation mode", "present mode", "slide mode"],
            actions=[
                Action("print", "Preparing Presentation Mode..."),
                Action("open_app", "powerpoint"),
                Action("open_app", "chrome"),
                Action("print", "Presentation Mode ready."),
            ],
            category="productivity",
        ))

        builtins.append(Command(
            name="data_mode",
            triggers=["data mode", "data analysis", "spreadsheet mode", "analytics mode"],
            actions=[
                Action("print", "Starting Data Analysis Mode..."),
                Action("open_app", "excel"),
                Action("open_app", "chrome"),
                Action("open_app", "calculator"),
                Action("print", "Data Mode activated."),
            ],
            category="productivity",
        ))

        builtins.append(Command(
            name="streaming_mode",
            triggers=["streaming mode", "start stream", "go live"],
            actions=[
                Action("print", "Preparing Stream Setup..."),
                Action("switch_desktop", "8"),
                Action("open_app", "obs"),
                Action("open_app", "discord"),
                Action("open_app", "chrome"),
                Action("print", "Streaming setup ready. Go live!"),
            ],
            requires_confirmation=True,
            category="entertainment",
        ))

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
    category: str = "general",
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
        category=category,
    )
    _router.register(cmd)
    if save:
        _router.save_command_to_db(cmd)
    return cmd


def create_commands_batch(definitions: list[dict]) -> List[Command]:
    """
    Bulk-create commands from a list of definitions.

    Example:
        create_commands_batch([
            {
                "name": "open_slack",
                "triggers": ["open slack"],
                "actions": [{"type": "open_app", "target": "slack"}],
                "category": "apps",
            },
            {
                "name": "open_zoom",
                "triggers": ["open zoom"],
                "actions": [{"type": "open_app", "target": "zoom"}],
                "category": "apps",
            },
        ])
    """
    commands = []
    for defn in definitions:
        action_objs = [Action.from_dict(a) for a in defn.get("actions", [])]
        cmd = Command(
            name=defn["name"],
            triggers=defn["triggers"],
            actions=action_objs,
            requires_confirmation=defn.get("requires_confirmation", False),
            source=defn.get("source", "user"),
            category=defn.get("category", "general"),
        )
        commands.append(cmd)
    _router.register_batch(commands, persist=True)
    return commands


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
        category="study",
    )
    _router.register(cmd)
    _router.save_command_to_db(cmd)
    return cmd


# --- Legacy Compatibility Wrappers -------------------------------------------

def execute_input_safe(text: str) -> bool:

    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_router.execute_input(text))
        return True

    except RuntimeError:
        return asyncio.run(_router.execute_input(text))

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


def get_router() -> CommandRouter:
    """Access the global router instance."""
    return _router


def get_command_stats() -> dict:
    """Return summary stats about loaded commands."""
    categories: Dict[str, int] = {}
    for cmd in _router.commands.values():
        categories[cmd.category] = categories.get(cmd.category, 0) + 1
    return {
        "total_commands": len(_router.commands),
        "indexed_triggers": _router._trigger_index.size,
        "categories": categories,
        "sources": list(set(c.source for c in _router.commands.values())),
    }


# --- Initialization ----------------------------------------------------------
_router.load_all()


# =============================================================================
# SCALING GUIDE
# =============================================================================
#
# How to add more commands without modifying this file:
#
# 1. EXTERNAL MODULES
#    Create files in commands/ directory. Each module can call create_command()
#    or create_commands_batch() at import time.
#
#    Example: commands/entertainment_commands.py
#    -------
#    from aureon import create_commands_batch
#    create_commands_batch([
#        {"name": "movie_night", "triggers": ["movie night", "watch movie"],
#         "actions": [{"type": "open_app", "target": "vlc"}], "category": "entertainment"},
#    ])
#
# 2. BATCH REGISTRATION
#    Use create_commands_batch() for bulk definitions (single DB transaction).
#
# 3. STUDY TOPICS
#    Add new subjects/topics to STUDY_TOPICS dict. They auto-generate commands.
#
# 4. CATEGORIES
#    Use the 'category' field to organize. Query with router.find_by_category().
#
# 5. PERFORMANCE
#    - Exact triggers resolve in O(1) via TriggerIndex.
#    - Fuzzy matching only runs when exact match fails.
#    - Batch DB writes minimize I/O.
#    - At 500+ commands, consider raising FUZZ_THRESHOLD to reduce false matches.
#
# =============================================================================


# --- Test Harness ------------------------------------------------------------
if __name__ == "__main__":
    COMMANDS_DIR.mkdir(exist_ok=True)

    stats = get_command_stats()
    print("\n" + "=" * 60)
    print("  AUREON Command Router - Test Harness")
    print("=" * 60)
    print(f"  Total commands: {stats['total_commands']}")
    print(f"  Indexed triggers: {stats['indexed_triggers']}")
    print(f"  Categories: {stats['categories']}")
    print(f"  Sources: {stats['sources']}")
    print()
    for cmd in sorted(_router.commands.values(), key=lambda c: (c.category, c.name)):
        print(f"  [{cmd.category:14s}] {cmd.name:25s} (source: {cmd.source:10s}) triggers={cmd.triggers[:3]}")
    print("\n" + "=" * 60)
    print("Try commands like:")
    print("  - dev mode")
    print("  - study maths complex numbers")
    print("  - open discord")
    print("  - go to desktop 3")
    print("  - gaming mode")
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
