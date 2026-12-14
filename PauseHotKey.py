import ctypes
from ctypes import wintypes
import logging
import os
import json
import sys

# ============================================================
#                   Logging (shared with main.py)
# ============================================================

def _get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _ensure_logger_to_main_file():
    root = logging.getLogger()
    if root.handlers:
        return

    try:
        cfg_path = os.path.join(_get_app_dir(), "config.json")
        if not os.path.exists(cfg_path):
            return
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        log_file = (cfg.get("logging") or {}).get("file")
        if not log_file:
            return

        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
        fh.setLevel(logging.INFO)
        root.addHandler(fh)
        root.setLevel(logging.INFO)
    except Exception:
        pass


_ensure_logger_to_main_file()
logger = logging.getLogger(__name__)

# ============================================================
#                   Win32 API Setup
# ============================================================

user32 = ctypes.windll.user32

EnumWindows = user32.EnumWindows
GetWindowTextW = user32.GetWindowTextW
GetWindowTextLengthW = user32.GetWindowTextLengthW
GetClassNameW = user32.GetClassNameW
IsWindowVisible = user32.IsWindowVisible
GetParent = user32.GetParent
GetWindowThreadProcessId = user32.GetWindowThreadProcessId

EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

# ============================================================
#                   Helper Functions
# ============================================================

def get_window_text(hwnd: int) -> str:
    length = GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    GetClassNameW(hwnd, buf, 256)
    return buf.value


def get_pid(hwnd: int) -> int:
    pid = wintypes.DWORD()
    GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def format_window_line(hwnd: int) -> str:
    title = get_window_text(hwnd)
    cls = get_class_name(hwnd)
    return (
        f'HWND=0x{hwnd:08X} | '
        f'PID={get_pid(hwnd)} | '
        f'Class="{cls}"'
        + (f' | Title="{title}"' if title else "")
    )

# ============================================================
#                TARGET FILTER (CRITICAL PART)
# ============================================================

def is_mapper_top_level(hwnd: int) -> bool:

    if not IsWindowVisible(hwnd):
        return False

    if GetParent(hwnd) != 0:
        return False

    cls = get_class_name(hwnd)
    if not cls.startswith("WindowsForms10.Window"):
        return False

    title = get_window_text(hwnd)
    if "Mapper.NET" not in title:
        return False

    return True

# ============================================================
#                     MAIN ENTRY
# ============================================================

def main():
    """
    Find and return the TOP-LEVEL Mapper.NET HWND.
    Returns:
        List[int]: [mapper_hwnd] or empty list if not found
    """
    _ensure_logger_to_main_file()
    found = []

    def _enum_proc(hwnd, lparam):
        if is_mapper_top_level(hwnd):
            found.append(hwnd)
            logger.info(format_window_line(hwnd))
        return True

    EnumWindows(EnumWindowsProc(_enum_proc), 0)

    return found


# ============================================================
#                  Standalone Debug
# ============================================================

if __name__ == "__main__":
    hwnds = main()
    print(f"Found {len(hwnds)} Mapper.NET windows:")
    for h in hwnds:
        print(f"  0x{h:08X}")