"""
We care abt total keystrokes and backspaces which is a friction signal and time window
We don't care abt the letters, words, sentences, content, etc.
Safe and legit
"""
from pynput import keyboard
import threading
import sqlite3
import time


class CadenceListener:
    """Keyboard listener that counts keystrokes and backspaces without storing key data."""
    
    def __init__(self):
        self.keystrokes_count = 0
        self.backspace_count = 0
        self.listener = None
        self._lock = threading.Lock()
    
    def _on_press(self, key):
        """Handle key press events."""
        with self._lock:
            self.keystrokes_count += 1
            
            # Check if it's a backspace key
            if key == keyboard.Key.backspace:
                self.backspace_count += 1
    
    def start(self):
        """Start the keyboard listener in the background."""
        self.listener = keyboard.Listener(on_press=self._on_press)
        self.listener.start()
    
    def stop(self):
        """Stop the keyboard listener."""
        if self.listener:
            self.listener.stop()
    
    def get_counts(self):
        """Get current keystroke and backspace counts."""
        with self._lock:
            return {
                'keystrokes_count': self.keystrokes_count,
                'backspace_count': self.backspace_count
            }
    
    def reset_counts(self):
        """Reset the counters to zero."""
        with self._lock:
            self.keystrokes_count = 0
            self.backspace_count = 0


# Global listener instance
_listener = None


def start_listener():
    """Start the global keyboard listener."""
    global _listener
    if _listener is None:
        _listener = CadenceListener()
        _listener.start()
    return _listener


def get_counts():
    """Get current keystroke and backspace counts."""
    if _listener is None:
        return {'keystrokes_count': 0, 'backspace_count': 0}
    return _listener.get_counts()


def reset_counts():
    """Reset the counters to zero."""
    if _listener:
        _listener.reset_counts()


def stop_listener():
    """Stop the global keyboard listener."""
    global _listener
    if _listener:
        _listener.stop()
        _listener = None


def flush_to_db(conn: sqlite3.Connection) -> None:
    """
    Flush accumulated cadence data to the database and reset counters.
    
    Args:
        conn: SQLite database connection
    """
    if _listener is None:
        return
    
    # Get current counts
    counts = _listener.get_counts()
    
    # Only flush if there's data to flush
    if counts['keystrokes_count'] == 0 and counts['backspace_count'] == 0:
        return
    
    # Insert into database with current UNIX timestamp
    timestamp = str(time.time())
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO cadence_logs (timestamp, keystrokes_count, backspace_count)
        VALUES (?, ?, ?)
    """, (timestamp, counts['keystrokes_count'], counts['backspace_count']))
    
    conn.commit()
    
    # Reset counters after flushing
    _listener.reset_counts()
