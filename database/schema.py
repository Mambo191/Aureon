"""
Database schema definition and initialization.
Creates the database and tables if they don't exist.
"""
import sqlite3


def init_db(db_path: str = "aureon.db") -> None:
    """
    Initialize the database and create tables if they don't exist.

    Args:
        db_path: Path to the SQLite database file (default: "aureon.db")
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create activity_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            app_name TEXT NOT NULL,
            window_title TEXT NOT NULL,
            duration REAL NOT NULL
        );
    """)

    # Create cadence_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cadence_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            keystrokes_count INTEGER NOT NULL,
            backspace_count INTEGER NOT NULL
        );
    """)

    # Create user_vibes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_vibes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            energy_level INTEGER NOT NULL,
            focus_state TEXT NOT NULL,
            notes TEXT
        );
    """)

    # Create system_flgas
    cursor.execute("""
           CREATE TABLE IF NOT EXISTS system_flags (
               key TEXT PRIMARY KEY,
               value TEXT,
               updated_at REAL
           );
       """)

    # Create user_memory
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            content TEXT,
            confidence REAL,
            last_updated REAL
        );

    """)

    # Create Convo memo
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation_memory (
        id INTEGER PRIMARY KEY,
        role TEXT,
        content TEXT,
        timestamp REAL
    );
    """)

    # Todo's schema
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT,
        done INTEGER,
        priority TEXT,
        due_date TEXT,
        created_at REAL
    )
    """)

    # Commands table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_commands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        triggers TEXT NOT NULL,
        actions TEXT NOT NULL,
        requires_confirmation INTEGER DEFAULT 0,
        source TEXT DEFAULT 'user',
        created_at REAL
    )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("✓ Database initialized successfully!")
    print("✓ All tables created with primary keys.")

