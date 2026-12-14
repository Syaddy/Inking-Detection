# py -3.12 checkfront.py
import ctypes
import ctypes.wintypes as wt
import psutil
import logging
import os
import sys
import json


def _get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _load_logging_file_from_config() -> str:
    try:
        app_dir = _get_app_dir()
        cfg_path = os.path.join(app_dir, "config.json")
        if not os.path.exists(cfg_path):
            return ""
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        path = (cfg.get("logging") or {}).get("file", "")
        return str(path or "").strip()
    except Exception:
        return ""


def _ensure_logger_to_main_file():
    root_logger = logging.getLogger()
    # If there's already a FileHandler, assume main.py (or host) configured logging.
    has_file_handler = any(isinstance(h, logging.FileHandler) for h in root_logger.handlers)
    if has_file_handler:
        return

    log_file = _load_logging_file_from_config()
    if not log_file:
        # No config-provided file; defer to main.py's logging setup.
        return

    # Ensure the log directory exists
    try:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    except Exception:
        # If this fails, just let main.py handle logging setup later
        return

    # Add a file handler to the root logger with a standard formatter
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    try:
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.INFO)
        fh.setFormatter(formatter)
        root_logger.addHandler(fh)
        # Keep default level INFO if not otherwise set
        if root_logger.level == logging.NOTSET:
            root_logger.setLevel(logging.INFO)
    except Exception:
        # If adding handler fails, proceed without
        pass


# Try to align logging immediately on import (safe to no-op if main sets it later)
_ensure_logger_to_main_file()

# Use a module logger (inherits root handlers and level)
logger = logging.getLogger(__name__)

# ============================================================
#                     Win32 API Setup
# ============================================================

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

GetForegroundWindow = user32.GetForegroundWindow
GetWindowTextW = user32.GetWindowTextW
GetWindowTextLengthW = user32.GetWindowTextLengthW
GetWindowThreadProcessId = user32.GetWindowThreadProcessId


def get_foreground_window_info():
    """
    Returns a dict describing the current foreground window:
      {
        "hwnd": int,
        "pid": int,
        "process_name": str,
        "exe_path": str,
        "window_title": str
      }
    Returns None if no foreground window exists.
    """
    hwnd = GetForegroundWindow()
    if not hwnd:
        return None

    # Get window title
    length = GetWindowTextLengthW(hwnd)
    title = ""
    if length > 0:
        buff = ctypes.create_unicode_buffer(length + 1)
        GetWindowTextW(hwnd, buff, length + 1)
        title = buff.value

    # Get PID
    pid_val = wt.DWORD()
    GetWindowThreadProcessId(hwnd, ctypes.byref(pid_val))
    pid = pid_val.value

    # Get process name and exe path
    proc_name = "<unknown>"
    exe_path = ""
    try:
        p = psutil.Process(pid)
        proc_name = p.name()
        exe_path = p.exe()
    except Exception:
        pass

    return {
        "hwnd": hwnd,
        "pid": pid,
        "process_name": proc_name,
        "exe_path": exe_path,
        "window_title": title,
    }


def main():
    """
    Logs the current foreground window info.
    Note: main.py can wrap this call and capture the log lines.
    """
    # Re-align logging just in case this is called before main's logger init
    _ensure_logger_to_main_file()

    info = get_foreground_window_info()
    if info:
        # Minimal line (as you had):
        logger.info(f"Window: {info['window_title']}")
        # If you want richer info, uncomment below:
        # logger.info(f"HWND: 0x{info['hwnd']:08X}")
        # logger.info(f"PID: {info['pid']}")
        # logger.info(f"Process: {info['process_name']}")
        # logger.info(f"Executable: {info['exe_path']}")
    else:
        logger.info("No foreground window detected.")
