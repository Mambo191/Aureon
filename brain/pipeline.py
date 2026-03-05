from .context_classifier import classify_context
from .session_aggregator import aggregate_sessions
from .reasoning import generate_insight
from .metrics_engine import generate_metrics

from brain.vibe_engine import update_user_vibe
from brain.memory_engine import (
    extract_memories,
    commit_memories,
    store_memory_db
)
from brain.pattern_engine import (
    extract_behavior_patterns,
    store_patterns
)
from .memory_engine import MemoryIdentifier
from .command_router import match_command, execute_command
import logging

logger = logging.getLogger("pipeline")

def ask_user(prompt: str) -> str:
    """
    Simple blocking prompt to confirm storing a memory.
    """
    try:
        return input(f"{prompt} (y/n): ").strip().lower()
    except EOFError:
        return "y"  # auto-confirm if input fails (CLI safety)

def process_logs(raw_events, confirm_memories=True):
    """
    raw_events format:
    [
        {
            "app": "vlc.exe",
            "title": "...",
            "path": "...",
            "timestamp": 123,
            "duration": 5
        }
    ]
    """

    enriched = []

    for e in raw_events:
        context = classify_context(
            e["app"],
            e["title"],
            e.get("path", "")
        )

        enriched.append({
            "app": e["app"],
            "title": e["title"],
            "context": context,
            "timestamp": e["timestamp"],
            "end": e["timestamp"] + e["duration"],
            "duration": e["duration"]
        })

    # 1. Build real sessions
    sessions = aggregate_sessions(enriched)

    # 2. Extract behavioral metrics
    metrics = generate_metrics(sessions)

    # 3. Update emotional + cognitive state
    update_user_vibe(metrics, metrics.get("focus", 0))

    # 4. Long-term memory learning with optional user confirmation
    memories = extract_memories(sessions)
    if confirm_memories:
        for mem in memories:
            if mem.get("confidence", 0) >= 0.65:
                response = ask_user(f"I noticed: '{mem['content']}'. Remember this?")
                if response.startswith("y"):
                    store_memory_db(mem)
    else:
        commit_memories(memories)

    # 5. Behavioral pattern learning
    patterns = extract_behavior_patterns(sessions)
    store_patterns(patterns)

    # 6. Human-style insight generation
    insight = generate_insight(sessions)

    return {
        "sessions": sessions,
        "metrics": metrics,
        "insight": insight,
        "memories": memories,
        "patterns": patterns
    }



def route_transcript(text: str):
    memo = MemoryIdentifier()
    logger.debug(f"Routing transcript: {text}")

    # 1️⃣ Command check
    command = match_command(text)
    if command:
        logger.info("ROUTER → COMMAND")
        execute_command(command)
        return "command"

    # 2️⃣ Memory detection
    memory = memo.analyze_memory(text)
    if memory["memory_candidate"]:
        logger.info("ROUTER → MEMORY")

        if memo.request_permission(memory):
            store_memory_db(memory)

        return "memory"

    # 3️⃣ Conversation fallback
    logger.info("ROUTER → CONVERSATION")
    return "conversation"