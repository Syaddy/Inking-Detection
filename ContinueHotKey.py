import ctypes
from ctypes import wintypes
import logging
import os
import json
import sys

# ============================================================
#            Logging: align with main.py's config.json
# ============================================================

def _get_app_dir() -> str:
    """
    Returns the directory where the software is located:
      - If frozen (PyInstaller EXE): directory of the executable
      - Otherwise: directory of this .py file
    """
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
        # Prefer config["logging"]["file"] if present
        path = (cfg.get("logging") or {}).get("file", "")
        return str(path or "").strip()
    except Exception:
        return ""


def _ensure_logger_to_main_file():

    root_logger = logging.getLogger()
    # If there's already a FileHandler, we assume main.py (or the host) has configured logging.
    has_file_handler = any(isinstance(h, logging.FileHandler) for h in root_logger.handlers)
    if has_file_handler:
        return

    log_file = _load_logging_file_from_config()
    if not log_file:
        # Defer to main.py's logging setup
        return

    # Ensure the directory exists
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
        # If adding handler fails, just proceed without
        pass


# Try to align logging immediately on import (safe to no-op if main sets it later)
_ensure_logger_to_main_file()

# Use a module logger (inherits root handlers and level)
logger = logging.getLogger(__name__)

# ============================================================
#                     Win32 API Setup
# ============================================================

user32 = ctypes.windll.user32

EnumWindows              = user32.EnumWindows
EnumChildWindows         = user32.EnumChildWindows
GetWindowTextW           = user32.GetWindowTextW
GetClassNameW            = user32.GetClassNameW
GetWindowTextLengthW     = user32.GetWindowTextLengthW
IsWindowVisible          = user32.IsWindowVisible
GetParent                = user32.GetParent
GetWindow                = user32.GetWindow
GetWindowThreadProcessId = user32.GetWindowThreadProcessId

# Callback prototype: BOOL CALLBACK EnumWindowsProc(HWND hwnd, LPARAM lParam)
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

GW_OWNER = 4  # used with GetWindow(hwnd, GW_OWNER) to get the owner of a window

TARGET_SUBSTRING = "Continue"  # Only show windows whose title contains this

def get_window_text(hwnd: int) -> str:
    """Return window title text for a given HWND."""
    length = GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    GetWindowTextW(hwnd, buf, length + 1)
    return buf.value

def get_class_name(hwnd: int) -> str:
    """Return the class name for a given HWND."""
    buf = ctypes.create_unicode_buffer(256)
    GetClassNameW(hwnd, buf, 256)
    return buf.value

def get_pid(hwnd: int) -> int:
    """Return the process ID for a given HWND."""
    pid = wintypes.DWORD()
    GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value

def format_window_line(hwnd: int, indent: str = "") -> str:
    """Build a readable line describing the window."""
    title = get_window_text(hwnd)
    cls   = get_class_name(hwnd)
    pid   = get_pid(hwnd)
    owner = GetWindow(hwnd, GW_OWNER)  # owner for modal/owned windows
    parent= GetParent(hwnd)

    # Heuristic: classic Win32 dialog class is "#32770"
    is_dialog = (cls == "#32770") or ("Dialog" in cls)

    label = f'{indent}HWND=0x{hwnd:08X} | PID={pid} | Class="{cls}"'
    if title:
        label += f' | Title="{title}"'
    if is_dialog:
        label += "  [DIALOG]"
    if owner:
        label += f' | Owner=0x{owner:08X}'
    if parent:
        label += f' | Parent=0x{parent:08X}'
    return label

def title_matches(hwnd: int) -> bool:
    """Return True if window's title equals 'Continue' (as per your previous filter)."""
    return get_window_text(hwnd) == "Continue"

def print_window(hwnd: int, indent: str = ""):
    """Print window info if visible and matches title filter."""
    if IsWindowVisible(hwnd) and title_matches(hwnd):
        logger.info(format_window_line(hwnd, indent))

def enum_child_windows(hwnd_parent: int, indent: str):
    """Enumerate child windows of a given parent (controls & nested dialogs)."""
    def _child_proc(hwnd, lparam):
        print_window(hwnd, indent=indent)
        return True
    EnumChildWindows(hwnd_parent, EnumWindowsProc(_child_proc), 0)

def main():
    """
    Enumerates top-level and child windows, logging those titled 'Continue'.
    Note: main.py wraps this call with a temporary handler that captures HWND lines.
    """
    # Re-align logging just in case this is called before main's logger init
    _ensure_logger_to_main_file()

    def _enum_proc(hwnd, lparam):
        if IsWindowVisible(hwnd):
            print_window(hwnd, indent="")
            enum_child_windows(hwnd, indent="  ")
        return True

    EnumWindows(EnumWindowsProc(_enum_proc), 0)