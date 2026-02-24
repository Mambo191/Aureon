"""
Activity collector for Aureon.
-------------------------------
Tracks the currently focused application and window.
Stores metadata only (no raw keystrokes or sensitive content).
"""
import ctypes
from ctypes import wintypes
import sys
import sqlite3
import time

last_window = None
last_timestamp = None


def get_active_window() -> dict[str, str]:
    """
    Get the currently active window information on Windows.
    Uses safe OS APIs (no hooks, no listeners).
    
    Returns:
        dict: {'app_name': str, 'window_title': str}
    """
    if sys.platform != 'win32':
        raise OSError("This function is Windows-only")
    
    # Load required Windows libraries
    user32 = ctypes.windll.user32
    psapi = ctypes.windll.psapi
    
    # Get the foreground window handle
    hwnd = user32.GetForegroundWindow()
    
    if not hwnd:
        return {'app_name': 'Unknown', 'window_title': 'Unknown'}
    
    # Get window title
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    window_title = buffer.value if buffer.value else 'Untitled'
    
    # Get process ID from window handle
    process_id = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
    
    # Get executable path from process ID
    process_handle = ctypes.windll.kernel32.OpenProcess(
        0x1000,  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
        False,
        process_id.value
    )
    
    if not process_handle:
        return {'app_name': 'Unknown', 'window_title': window_title}
    
    try:
        # Get module file name
        exe_path = ctypes.create_unicode_buffer(260)  # MAX_PATH
        size = wintypes.DWORD(260)
        
        # Try QueryFullProcessImageNameW first (Windows Vista+)
        if hasattr(ctypes.windll.kernel32, 'QueryFullProcessImageNameW'):
            if ctypes.windll.kernel32.QueryFullProcessImageNameW(
                process_handle, 0, exe_path, ctypes.byref(size)
            ):
                exe_path_str = exe_path.value
            else:
                # Fallback to GetModuleFileNameExW
                psapi.GetModuleFileNameExW(process_handle, None, exe_path, 260)
                exe_path_str = exe_path.value
        else:
            # Fallback for older Windows
            psapi.GetModuleFileNameExW(process_handle, None, exe_path, 260)
            exe_path_str = exe_path.value
        
        # Extract app name from path (just the executable name)
        app_name = exe_path_str.split('\\')[-1] if exe_path_str else 'Unknown'
        
    finally:
        ctypes.windll.kernel32.CloseHandle(process_handle)
    
    return {'app_name': app_name, 'window_title': window_title}


def log_activity(conn: sqlite3.Connection) -> None:
    """
    Log the current active window activity to the database.
    
    Args:
        conn: SQLite database connection
    """
    global last_window, last_timestamp

    current = get_active_window()
    now = time.time()

    if last_window is None:
        last_window = current
        last_timestamp = now
        return

    if current != last_window:
        duration = now - last_timestamp
        cursor = conn.cursor()
        cursor.execute("""
                    INSERT INTO activity_logs (timestamp, app_name, window_title, duration)
                    VALUES (?, ?, ?, ?)
                """, (
            str(last_timestamp),
            last_window['app_name'],
            last_window['window_title'],
            duration
        ))

        conn.commit()

        last_window = current
        last_timestamp = now
