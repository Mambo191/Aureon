import asyncio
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
from typing import Any, Optional

try:
    from rapidfuzz import fuzz
except ImportError:
    raise ImportError("Install rapidfuzz: pip install rapidfuzz")

try:
    import pyautogui
except ImportError:
    pyautogui = None

# ─── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[AUREON] %(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("aureon")

# ─── Constants ──────────────────────────────────────────────────────────────
FUZZ_THRESHOLD = 80
DB_PATH = Path(__file__).parent / "aureon_commands.db"

# ─── Known App Paths (Windows) ──────────────────────────────────────────────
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
}


def _resolve_app(name: str) -> Optional[str]:
    key = name.lower().strip()
    candidates = KNOWN_APPS.get(key, [shutil.which(key) or key])
    for p in candidates:
        if p and (shutil.which(p) or Path(p).is_file()):
            return p
    return None


# ─── Action Types ───────────────────────────────────────────────────────────
@dataclass
class Action:
    action_type: str          # "open_app" | "switch_desktop" | "delay" | "keystroke" | "print"
    target: str = ""          # app name, desktop number, message, key combo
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
    tag = f"Step {step}/{total}"
    try:
        if action.action_type == "open_app":
            path = _resolve_app(action.target)
            if not path:
                log.error(f"{tag} — App not found: {action.target}")
                return False
            cmd = [path] + action.args
            log.info(f"{tag} — Opening {action.target} ({path})")
            subprocess.Popen(cmd, shell=False)
            return True

        elif action.action_type == "switch_desktop":
            desktop_num = int(action.target) if action.target else 1
            log.info(f"{tag} — Switching to desktop {desktop_num}")
            if pyautogui is None:
                log.warning("pyautogui not installed — desktop switch skipped")
                return False
            current = 1
            direction = desktop_num - current
            key = "right" if direction > 0 else "left"
            for _ in range(abs(direction)):
                pyautogui.hotkey("win", "ctrl", key)
                await asyncio.sleep(0.3)
            return True

        elif action.action_type == "delay":
            seconds = float(action.target) if action.target else 1.0
            log.info(f"{tag} — Waiting {seconds}s")
            await asyncio.sleep(seconds)
            return True

        elif action.action_type == "keystroke":
            if pyautogui is None:
                log.warning("pyautogui not installed — keystroke skipped")
                return False
            keys = action.target.split("+")
            log.info(f"{tag} — Pressing {action.target}")
            pyautogui.hotkey(*keys)
            return True

        elif action.action_type == "print":
            log.info(f"{tag} — {action.target}")
            return True

        else:
            log.warning(f"{tag} — Unknown action type: {action.action_type}")
            return False

    except Exception as e:
        log.error(f"{tag} — Failed: {e}")
        return False


# ─── Command ────────────────────────────────────────────────────────────────
@dataclass
class Command:
    name: str
    triggers: list[str]
    actions: list[Action]
    requires_confirmation: bool = False
    source: str = "built-in"

    async def execute(self, extra_args: Optional[dict[str, Any]] = None):
        log.info(f"▶ Executing command: {self.name} ({len(self.actions)} steps)")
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
                log.warning(f"Action {i} failed — continuing...")

        elapsed = time.perf_counter() - start
        success = sum(results)
        log.info(
            f"✓ {self.name} complete — {success}/{len(results)} succeeded in {elapsed:.2f}s"
        )

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "triggers": self.triggers,
            "actions": [a.to_dict() for a in self.actions],
            "requires_confirmation": self.requires_confirmation,
        }


# ─── Command Router ─────────────────────────────────────────────────────────
class CommandRouter:
    def __init__(self, db_path: Path = DB_PATH):
        self.commands: list[Command] = []
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                triggers TEXT NOT NULL,
                actions TEXT NOT NULL,
                requires_confirmation INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()
        conn.close()

    def _load_from_db(self):
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute(
            "SELECT name, triggers, actions, requires_confirmation FROM user_commands"
        ).fetchall()
        conn.close()
        for name, triggers_json, actions_json, confirm in rows:
            triggers = json.loads(triggers_json)
            actions = [Action.from_dict(a) for a in json.loads(actions_json)]
            cmd = Command(name=name, triggers=triggers, actions=actions,
                          requires_confirmation=bool(confirm), source="user")
            self.commands.append(cmd)
        log.info(f"Loaded {len(rows)} user command(s) from DB")

    def save_command_to_db(self, cmd: Command):
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT OR REPLACE INTO user_commands (name, triggers, actions, requires_confirmation) VALUES (?, ?, ?, ?)",
            (cmd.name, json.dumps(cmd.triggers),
             json.dumps([a.to_dict() for a in cmd.actions]),
             int(cmd.requires_confirmation)),
        )
        conn.commit()
        conn.close()

    def register(self, cmd: Command):
        self.commands.append(cmd)
        log.info(f"Registered command: {cmd.name} (triggers: {cmd.triggers})")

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

    def load_all(self):
        self.commands.clear()
        self.register_builtin_commands()
        self._load_from_db()

    # ── Matching ────────────────────────────────────────────────────────────
    def match(self, user_input: str) -> Optional[Command]:
        user_input = user_input.lower().strip()
        best_cmd, best_score = None, 0
        for cmd in self.commands:
            for trigger in cmd.triggers:
                score = fuzz.ratio(user_input, trigger.lower())
                partial = fuzz.partial_ratio(user_input, trigger.lower())
                combined = max(score, partial)
                if combined > best_score:
                    best_score = combined
                    best_cmd = cmd
        if best_score >= FUZZ_THRESHOLD:
            log.info(f"Matched '{user_input}' → {best_cmd.name} (score: {best_score})")
            return best_cmd
        return None

    # ── Natural Language Handler ────────────────────────────────────────────
    async def handle_nl_command(self, user_input: str) -> bool:
        """Parse NL commands dynamically like 'play <song> on Spotify'."""
        # Spotify
        match = re.match(r"play (.+) on spotify", user_input, re.I)
        if match:
            song = match.group(1)
            actions = [
                Action("print", f"🎵 Playing '{song}' on Spotify"),
                Action("open_app", "spotify", [song])
            ]
            cmd = Command(name=f"play_{song}", triggers=[user_input], actions=actions, source="user")
            self.register(cmd)
            self.save_command_to_db(cmd)
            await cmd.execute()
            return True
        # Open URL in Chrome
        match = re.match(r"open (https?://\S+) in chrome", user_input, re.I)
        if match:
            url = match.group(1)
            actions = [
                Action("print", f"🌐 Opening {url} in Chrome"),
                Action("open_app", "chrome", [url])
            ]
            cmd = Command(name=f"open_{url}", triggers=[user_input], actions=actions, source="user")
            self.register(cmd)
            self.save_command_to_db(cmd)
            await cmd.execute()
            return True
        return False

    async def execute_input(self, user_input: str, extra_args: Optional[dict] = None):
        cmd = self.match(user_input)
        if cmd:
            await cmd.execute(extra_args)
        else:
            handled = await self.handle_nl_command(user_input)
            if not handled:
                log.warning(f"Unknown command: {user_input}")


# ─── Example Macros ─────────────────────────────────────────────────────────
def create_study_mode_command() -> Command:
    return Command(
        name="study_mode",
        triggers=["start study mode", "study mode", "study session", "open study mode"],
        actions=[
            Action("print", "🎓 Starting Study Mode..."),
            Action("switch_desktop", "2"),
            Action("delay", "1"),
            Action("open_app", "vscode"),
            Action("delay", "1.5"),
            Action("open_app", "chrome", ["https://classroom.google.com"]),
            Action("delay", "1"),
            Action("open_app", "spotify"),
            Action("print", "✅ Study Mode activated — focus time!"),
        ],
        requires_confirmation=True,
        source="user",
    )


def create_work_mode_command() -> Command:
    return Command(
        name="work_mode",
        triggers=["start work mode", "work mode", "work session"],
        actions=[
            Action("print", "💼 Starting Work Mode..."),
            Action("switch_desktop", "3"),
            Action("delay", "1"),
            Action("open_app", "vscode"),
            Action("delay", "1"),
            Action("open_app", "chrome", ["https://github.com"]),
            Action("delay", "1"),
            Action("open_app", "terminal"),
            Action("print", "✅ Work Mode activated — let's build!"),
        ],
        requires_confirmation=True,
        source="user",
    )

# ─────────────────────────────────────────────
# Global Router Instance (for Aureon pipeline)
# ─────────────────────────────────────────────

_router = CommandRouter()
_router.load_all()


def match_command(user_input: str):
    """
    Compatibility wrapper for older Aureon pipeline.
    Returns a command object if matched.
    """
    return _router.match(user_input)


def execute_command(cmd, text: str | None = None):
    """
    Execute a matched command.
    """
    if cmd is None:
        return False

    try:
        asyncio.run(cmd.execute())
        return True
    except RuntimeError:
        # if already in async loop
        loop = asyncio.get_event_loop()
        loop.create_task(cmd.execute())
        return True


# ─────────────────────────────────────────────
# Add Command Programmatically
# ─────────────────────────────────────────────

def add_command(name: str, triggers: list[str], actions: list[dict]):
    """
    Dynamically add a new command.

    Example:
    add_command(
        "open_discord",
        ["open discord", "launch discord"],
        [{"type": "open_app", "target": "discord"}]
    )
    """

    action_objs = [Action.from_dict(a) for a in actions]

    cmd = Command(
        name=name,
        triggers=triggers,
        actions=action_objs,
        source="user",
    )

    _router.register(cmd)
    _router.save_command_to_db(cmd)
    _router.reload_user_commands()

    log.info(f"New command added → {name}")
    return cmd

# ─── Test Harness ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    router = CommandRouter()
    router.load_all()

    # Save example commands
    router.save_command_to_db(create_study_mode_command())
    router.save_command_to_db(create_work_mode_command())
    router.load_all()

    print("\n" + "=" * 60)
    print("  AUREON Command Router — Test Harness")
    print("=" * 60)
    print(f"  Loaded {len(router.commands)} commands\n")
    for cmd in router.commands:
        print(f"  • {cmd.name:20s} triggers={cmd.triggers}")
    print("\n" + "=" * 60)

    # Interactive loop
    while True:
        try:
            user_input = input("\n[YOU] > ").strip()
            if not user_input or user_input.lower() in ("quit", "exit"):
                print("[AUREON] Goodbye!")
                break
            asyncio.run(router.execute_input(user_input))
        except KeyboardInterrupt:
            print("\n[AUREON] Interrupted. Goodbye!")
            break