"""
Entry point for the Aureon project.

As a beginner, you can ignore most of the internal details for now and just run:

    python -m aureon.cli

from this folder to start the simple "Digital Pulse" vibe check loop.
"""

if __name__ == "__main__":
    # We intentionally keep this file minimal. The real logic lives in the
    # aureon/ package so we can grow the project over time.
    from aureon.cli import run_vibe_check_loop

    run_vibe_check_loop()


