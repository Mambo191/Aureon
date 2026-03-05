import re
import logging
import threading
import time
from rapidfuzz import process, fuzz

logger = logging.getLogger("command_palette")

COMMANDS = []
FUZZ_THRESHOLD = 80

class Command:
    def __init__(self, name, triggers, action, requires_confirmation=False):
        self.name = name
        self.triggers = triggers
        self.action = action
        self.requires_confirmation = requires_confirmation

def register_command(command: Command):
    COMMANDS.append(command)
    logger.info(f"Registered command: {command.name}")


def _flatten_triggers():
    mapping = {}
    for cmd in COMMANDS:
        for trig in cmd.triggers:
            mapping[trig] = cmd
    return mapping


def match_command(text: str):
    text = text.lower().strip()
    trigger_map = _flatten_triggers()

    if not trigger_map:
        return None

    best, score, _ = process.extractOne(
        text,
        list(trigger_map.keys()),
        scorer=fuzz.ratio
    )

    if score >= FUZZ_THRESHOLD:
        logger.debug(f"Matched '{text}' → '{best}' ({score})")
        return trigger_map[best]

    return None


def execute_command(command: Command, context=None):
    def runner():
        start = time.time()
        try:
            command.action()
            latency = (time.time() - start) * 1000
            logger.info(f"Executed {command.name} in {latency:.1f}ms")
        except Exception as e:
            logger.error(f"Command failed: {e}")

    threading.Thread(target=runner, daemon=True).start()
