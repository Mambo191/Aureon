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
memo = MemoryIdentifier()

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

    sessions = aggregate_sessions(enriched)

    metrics = generate_metrics(sessions)

    update_user_vibe(metrics, metrics.get("focus", 0))

    memories = extract_memories(sessions)

    for mem in memories:
        if mem.get("confidence", 0) >= 0.65:
            logger.info(f"AUREON LEARNED MEMORY → {mem['content']}")
            store_memory_db(mem)
    else:
        commit_memories(memories)

    patterns = extract_behavior_patterns(sessions)
    store_patterns(patterns)

    insight = generate_insight(sessions)

    return {
        "sessions": sessions,
        "metrics": metrics,
        "insight": insight,
        "memories": memories,
        "patterns": patterns
    }



def route_transcript(text: str):
    logger.debug(f"Routing transcript: {text}")

    # 1️⃣ Command check
    command = match_command(text)
    if command:
        logger.info("ROUTER → COMMAND")
        execute_command(command)
        return "command"

    # 2️⃣ Memory detection
    memory = memo.analyze_memory(text)
    commit_memories(memory)

    # 3️⃣ Conversation fallback
    logger.info("ROUTER → CONVERSATION")
    return "conversation"