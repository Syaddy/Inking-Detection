import sys
import os
import cv2
from datetime import datetime
import logging
import time

# ------------------------------------------------------------------------------
# Global session pointer
# ------------------------------------------------------------------------------
CURRENT_SESSION = None

# ------------------------------------------------------------------------------
# Utility: asset path (for PyInstaller compatibility)
# ------------------------------------------------------------------------------
def asset_path(*parts):
    """
    Returns the best available absolute path to embedded resources.
    Handles both source runs and PyInstaller one-folder/one-file bundles.
    """
    candidates = []

    # PyInstaller one-file / one-dir bundle
    if getattr(sys, "frozen", False):
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root:
            candidates.append(os.path.join(bundle_root, *parts))
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        candidates.append(os.path.join(exe_dir, *parts))
        candidates.append(os.path.join(exe_dir, "_internal", *parts))

    # Local project tree fallback
    project_root = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(project_root, *parts))

    # Also allow relative path resolution from CWD when launched from another folder
    candidates.append(os.path.join(os.getcwd(), *parts))

    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    # Fallback to the most likely frozen-build location.
    fallback = os.path.join(getattr(sys, "_MEIPASS", project_root), *parts)
    return os.path.normpath(fallback)

# ------------------------------------------------------------------------------
# Ensure a daily folder exists: YOLO_snapshots/session_YYYYMMDD/
# Returns the absolute path to that folder.
# ------------------------------------------------------------------------------
def ensure_daily_session(base_folder="YOLO_snapshots"):
    """
    Ensure there's a day folder base_folder/session_YYYYMMDD.
    Also ensures base_folder/session_YYYYMMDD/manual_snapshots exists.
    Returns the absolute day-folder path.
    """
    os.makedirs(base_folder, exist_ok=True)
    today_name = datetime.now().strftime("session_%Y%m%d")
    day_path = os.path.join(base_folder, today_name)
    os.makedirs(day_path, exist_ok=True)
    os.makedirs(os.path.join(day_path, "manual_snapshots"), exist_ok=True)
    return os.path.abspath(day_path)

# ------------------------------------------------------------------------------
# Start (or reuse) a session folder by DATE ONLY
# Structure: YOLO_snapshots/session_YYYYMMDD/
# If called multiple times in the same day, the same path is reused.
# ------------------------------------------------------------------------------
def start_new_session(base_folder="YOLO_snapshots", session_name=None):
    """
    Create (or reuse) a date-based session folder under the provided base_folder.
    Structure: YOLO_snapshots/session_YYYYMMDD/

    If session_name is provided, it will be used verbatim (no time suffix).
    If not provided, it defaults to today's date: session_YYYYMMDD.

    Returns the absolute path to the session folder.
    """
    global CURRENT_SESSION

    os.makedirs(base_folder, exist_ok=True)

    if session_name is None:
        # Date-only session name
        session_name = datetime.now().strftime("session_%Y%m%d")
    else:
        # Sanitize any accidental spaces
        session_name = session_name.strip().replace(" ", "_")

    session_path = os.path.join(base_folder, session_name)

    # Create if not exists. If exists, we reuse it (no time-based duplication).
    os.makedirs(session_path, exist_ok=True)

    CURRENT_SESSION = os.path.abspath(session_path)
    logging.info(f"Session ready: {CURRENT_SESSION}")
    return CURRENT_SESSION

# ------------------------------------------------------------------------------
# Blur/quality helpers
# ------------------------------------------------------------------------------
def calculate_blur_percentage(image):
    """
    Returns (variance_of_laplacian, blur_percentage[0..100]).
    A higher variance generally means a sharper image.
    """
    if image is None:
        return 0.0, 0.0
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    # Simple linear scaling; adjust divisor as needed for your optics
    blur_percentage = min(100.0, max(0.0, variance / 100.0))
    return variance, blur_percentage

# ------------------------------------------------------------------------------
# Snapshot saving utilities
# ------------------------------------------------------------------------------
def save_snapshot(image, label_type, blur_threshold=10.0):
    """
    Save a snapshot under CURRENT_SESSION/<label_type>/<label_type>_<timestamp>.jpg
    Only saves if variance_of_laplacian >= blur_threshold.
    Returns the absolute save path, or None if not saved.
    """
    global CURRENT_SESSION
    if CURRENT_SESSION is None:
        logging.warning("No active session! Call start_new_session() first.")
        return None

    variance, _ = calculate_blur_percentage(image)
    if variance < blur_threshold:
        logging.info(f"Image too blurry (variance={variance:.2f} < {blur_threshold}); not saved.")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    save_dir = os.path.join(CURRENT_SESSION, label_type)
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, f"{label_type}_{timestamp}.jpg")
    cv2.imwrite(save_path, image)
    return os.path.abspath(save_path)

def save_snapshot_multiple(image, folders, blur_threshold=10.0):
    """
    Save the same image into multiple label folders.
    Returns a list of saved paths (may be empty).
    """
    saved_paths = []
    for f in folders:
        path = save_snapshot(image, f, blur_threshold=blur_threshold)
        if path:
            saved_paths.append(path)
    return saved_paths

def save_snapshot_pair(image_with_boxes, raw_image, label_type, blur_threshold=10.0):
    """
    Save two images (with boxes and raw) into the same label folder.
    Returns (path_with_boxes, path_raw)
    """
    path_with_boxes = save_snapshot(image_with_boxes, label_type, blur_threshold)
    path_raw = save_snapshot(raw_image, label_type, blur_threshold)
    return path_with_boxes, path_raw

def save_manual_snapshot(
    image,
    folder_name="manual_snapshots",
    day_folder=None,
    blur_threshold=10.0,
    force_daily=False
):
    """
    Save manual snapshot.

    If force_daily=True or there is no CURRENT_SESSION, saves under:
        <day_folder or ensure_daily_session()>/manual_snapshots/<folder_name>/<folder_name>_<timestamp>.jpg

    Otherwise, if a session is active, saves under:
        CURRENT_SESSION/manual_snapshots/<folder_name>/<folder_name>_<timestamp>.jpg

    Returns the absolute save path, or None if not saved.
    """
    global CURRENT_SESSION
    if image is None:
        logging.warning("No image provided for manual snapshot.")
        return None

    variance, _ = calculate_blur_percentage(image)
    if variance < blur_threshold:
        logging.info(f"Image too blurry (variance={variance:.2f} < {blur_threshold}); not saved.")
        return None

    # Decide root for manual snapshots
    if force_daily or CURRENT_SESSION is None:
        if day_folder is None:
            day_folder = ensure_daily_session()
        manual_root = os.path.join(day_folder, "manual_snapshots")
    else:
        manual_root = os.path.join(CURRENT_SESSION, "manual_snapshots")

    save_dir = os.path.join(manual_root, folder_name)
    os.makedirs(save_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    save_path = os.path.join(save_dir, f"{folder_name}_{timestamp}.jpg")
    cv2.imwrite(save_path, image)
    logging.info(f"Manual snapshot saved to: {save_path}")
    return os.path.abspath(save_path)

# ----------------------------------------------------------------------------
# Shared inspection violation label
# ----------------------------------------------------------------------------
VIOLATION_LABELS = {
    'prober_offset': 'PROBER OFFSET DETECTED',
    'missing': 'MISSING INK DETECTED',
    'shape': 'WRONG SHAPE DETECTED',
    'small': 'TOO SMALL DETECTED',
    'intersect': 'INTERSECT DETECTED',
}


def get_violation_label(violation_type):
    """Return the standard evidence-frame label for an inspection violation."""
    key = str(violation_type or '').strip().lower()
    if not key:
        return None
    return VIOLATION_LABELS.get(key, f'{key.upper()} DETECTED')


def draw_violation_label(img, violation_type, font_scale=0.45, thickness=1, y=None, ref_box=None):
    """Draw a compact white-on-red violation label at Ref1's top-left border."""
    if img is None:
        return img

    label = get_violation_label(violation_type)
    if not label:
        return img

    try:
        h, w = img.shape[:2]
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_w, text_h = cv2.getTextSize(label, font, font_scale, thickness)[0]

        if ref_box is not None:
            rx1, ry1, rx2, ry2 = map(int, ref_box)
            text_x = max(0, rx1)
            text_y = max(text_h + 2, ry1 - 3)
        else:
            text_x = max(0, min((w - text_w) // 2, w - text_w - 2))
            requested_y = 100 if y is None else int(y)
            text_y = max(text_h + 2, min(requested_y, h - 2))

        if ref_box is not None:
            rect_top = ry1 - text_h - 7
            rect_bottom = ry1
        else:
            rect_top = text_y - text_h - 3
            rect_bottom = text_y + 3

        cv2.rectangle(
            img,
            (text_x - 2, rect_top),
            (min(w - 1, text_x + text_w + 2), rect_bottom),
            (0, 0, 255),
            -1,
        )
        cv2.putText(
            img,
            label,
            (text_x, text_y),
            font,
            font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA,
        )
    except Exception:
        logging.exception("Failed to draw shared violation label")

    return img


# ------------------------------------------------------------------------------
# Image crop helper
# ------------------------------------------------------------------------------
def crop_and_pad(img, box, pad=4):
    """
    Crop image with padded bounding box [x1, y1, x2, y2].
    Returns a copy of the cropped region, or None if invalid.
    """
    if img is None:
        return None
    x1, y1, x2, y2 = map(int, box)
    h, w = img.shape[:2]
    x1 = max(0, x1 - pad)
    y1 = max(0, y1 - pad)
    x2 = min(w - 1, x2 + pad)
    y2 = min(h - 1, y2 + pad)
    if x2 <= x1 or y2 <= y1:
        return None
    return img[y1:y2, x1:x2].copy()

# ------------------------------------------------------------------------------
# Camera enumeration
# ------------------------------------------------------------------------------
def list_available_cameras(max_devices=6, backend=cv2.CAP_DSHOW):
    """
    Returns a list of available camera indices.
    On Windows you can use CAP_DSHOW; on Linux, consider CAP_V4L.
    """
    available = []
    for i in range(max_devices):
        cap = cv2.VideoCapture(i, backend)
        if cap is not None and cap.isOpened():
            available.append(i)
            cap.release()
    return available

# ------------------------------------------------------------------------------
# Session-based logging config (call once in your app entry point)
# Logs are organized by session directory instead of by date
# ------------------------------------------------------------------------------
class _FilteredLogHandler(logging.Handler):
    """Custom handler that filters logs to only show Session ready and Bad inking messages."""
    def emit(self, record):
        msg = record.getMessage()
        # Only log Session ready or Bad inking messages
        if "Session ready" in msg or "Bad inking detected" in msg:
            self.format(record)

def configure_logging(level=logging.INFO, session_dir=None):
    """
    Configure logging for the application.
    
    If session_dir is provided, logs will be written to session_dir/session.log
    Only INFO/WARNING messages containing "Session ready" or "Bad inking detected" are logged.
    
    If session_dir is None, uses simple console logging.
    """
    import logging.handlers
    
    class MillisecondFormatter(logging.Formatter):
        """Custom formatter that includes milliseconds in timestamp"""
        def formatTime(self, record, datefmt=None):
            ct = self.converter(record.created)
            s = time.strftime("%Y-%m-%d %H:%M:%S", ct)
            ms = int((record.created - int(record.created)) * 1000)
            return f"{s},{ms:03d}"
    
    formatter = MillisecondFormatter("%(asctime)s - %(levelname)s - %(message)s")
    
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing file handlers to avoid duplicates (keep console handlers)
    for handler in list(root_logger.handlers):
        if isinstance(handler, logging.FileHandler) and not isinstance(handler, logging.StreamHandler):
            root_logger.removeHandler(handler)
    
    if session_dir:
        # Session-based logging with filtering
        try:
            os.makedirs(session_dir, exist_ok=True)
            log_file = os.path.join(session_dir, "session.log")
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(logging.INFO)  # Only INFO and above
            file_handler.setFormatter(formatter)
            
            # Add custom filter for only relevant messages
            def session_filter(record):
                msg = record.getMessage()
                # Only log INFO and WARNING level messages with specific patterns
                if record.levelno >= logging.INFO:
                    return "Session ready" in msg or "Bad inking detected" in msg
                return False
            
            file_handler.addFilter(session_filter)
            root_logger.addHandler(file_handler)
            logging.debug(f"Session logging initialized: {log_file}")
        except Exception as e:
            logging.warning(f"Failed to setup session logging: {e}")
    else:
        # Console-only logging (fallback for initialization)
        if not any(isinstance(h, logging.StreamHandler) for h in root_logger.handlers):
            console_handler = logging.StreamHandler()
            console_handler.setLevel(level)
            console_handler.setFormatter(formatter)
            root_logger.addHandler(console_handler)

def save_raw_snapshot(frame, folder_name, day_folder):
    if frame is None or not day_folder:
        return None

    try:
        target_dir = os.path.join(day_folder, folder_name)
        os.makedirs(target_dir, exist_ok=True)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = os.path.join(target_dir, f"{ts}_raw.png")

        ok = cv2.imwrite(path, frame)
        return path if ok else None
    except Exception as e:
        logging.exception(f"save_raw_snapshot error: {e}")
        return None

def get_etx_code(config, command_name: str, etx_key: str) -> int:
    """
    Get ETX code from config dynamically.
    
    Args:
        config: Configuration dictionary (from config.json)
        command_name: Command name (e.g., 'START_LOT', 'START_WAFER', 'INSP_TEST', 'INKDOT_DISTANCE')
        etx_key: ETX key name (e.g., 'success', 'model_unloaded', 'blurry_image')
    
    Returns:
        ETX code value from config, or 0 if not found
    
    Example:
        >>> get_etx_code(config, 'START_WAFER', 'model_unloaded')
        1
        >>> get_etx_code(config, 'START_WAFER', 'blurry_image')
        2
        >>> get_etx_code(config, 'UNKNOWN', 'unknown_key')
        0  # Returns 0 as fallback
    """
    try:
        # Navigate: config -> command_codes -> {command_name} -> etx -> {etx_key}
        command_codes = config.get('command_codes', {})
        command_section = command_codes.get(command_name, {})
        etx_section = command_section.get('etx', {})
        return etx_section.get(etx_key, 0)
    except (KeyError, TypeError, AttributeError):
        # If any key is missing or config is malformed, return 0
        logging.warning(f"ETX code not found: {command_name}.{etx_key} - returning 0")
        return 0

def is_etx_code_enabled(config, command_name: str, etx_key: str, inspection_mode: str = None) -> bool:
    """
    Check if a specific ETX code is enabled for a command.
    
    Checks in this order:
    1. Global setting (applies to all commands unless overridden)
    2. Command-specific setting (overrides global)
    
    Args:
        config: Configuration dictionary (from config.json)
        command_name: Command name (e.g., 'START_LOT', 'START_WAFER', 'INSP_TEST', 'INSP_SKIP')
        etx_key: ETX key name (e.g., 'success', 'missing_ink', 'model_unloaded')
    
    Returns:
        True if the ETX code is enabled (default: True if not configured)
        False if explicitly disabled in config (globally or command-specific)
    
    Example - Disable missing_ink globally (for all commands):
        "enabled_etx_codes": {
            "global": {
                "missing_ink": false  ← Disabled for ALL commands
            }
        }
    
    Example - Disable missing_ink only for INSP_TEST:
        "enabled_etx_codes": {
            "global": {
                "missing_ink": true  ← Enabled globally
            },
            "INSP_TEST": {
                "missing_ink": false  ← Disabled only for INSP_TEST
            }
        }
    
    Example - Enable missing_ink globally but disable for specific commands:
        "enabled_etx_codes": {
            "global": {
                "missing_ink": true  ← Enabled for all
            },
            "INSP_SKIP": {
                "missing_ink": false  ← Disabled only for INSP_SKIP
            }
        }
    """
    try:
        # Determine inspection mode to use: explicit param -> persisted config -> default mode -> IDI
        mode = inspection_mode or config.get('current_inspection_mode') or (config.get('inspection_modes') or {}).get('default_mode') or 'IDI'

        # If the ETX key is 'missing_ink' treat it as disabled globally.
        # This removes the missing_ink (ETX=7) logic without changing all call sites.
        if etx_key == 'missing_ink':
            return False

        # First, try mode-specific configuration (new schema)
        by_mode = config.get('enabled_etx_codes_by_mode', {}) if isinstance(config.get('enabled_etx_codes_by_mode', {}), dict) else {}
        mode_section = by_mode.get(mode, {}) if isinstance(by_mode, dict) else {}

        if mode_section:
            # Mode-global
            global_section = mode_section.get('global', {})
            if etx_key in global_section:
                global_enabled = bool(global_section.get(etx_key, True))
                if not global_enabled:
                    return False

            # Mode command-specific override
            command_section = mode_section.get(command_name, {})
            if etx_key in command_section:
                return bool(command_section.get(etx_key, True))

            if etx_key in global_section:
                return bool(global_section.get(etx_key, True))

        # Next, support the current config schema where enabled ETX flags live
        # inside `IDI_MODE.enabled_etx_codes` / `DIE_COUNT_MODE.enabled_etx_codes`.
        mode_key = 'DIE_COUNT_MODE' if str(mode).strip().lower() == 'die count' else 'IDI_MODE'
        mode_cfg = config.get(mode_key, {}) if isinstance(config.get(mode_key, {}), dict) else {}
        mode_enabled_etx = mode_cfg.get('enabled_etx_codes', {}) if isinstance(mode_cfg.get('enabled_etx_codes', {}), dict) else {}

        if mode_enabled_etx:
            mode_global = mode_enabled_etx.get('global', {}) if isinstance(mode_enabled_etx.get('global', {}), dict) else {}
            if etx_key in mode_global:
                mode_global_enabled = bool(mode_global.get(etx_key, True))
                if not mode_global_enabled:
                    return False

            mode_command = mode_enabled_etx.get(command_name, {}) if isinstance(mode_enabled_etx.get(command_name, {}), dict) else {}
            if etx_key in mode_command:
                return bool(mode_command.get(etx_key, True))

            if etx_key in mode_global:
                return bool(mode_global.get(etx_key, True))

        # Fallback to legacy enabled_etx_codes schema for backward compatibility
        enabled_etx_codes = config.get('enabled_etx_codes', {})

        # First check: Is there a global setting for this ETX key?
        global_section = enabled_etx_codes.get('global', {})
        if etx_key in global_section:
            global_enabled = bool(global_section.get(etx_key, True))
            # If globally disabled, return False (disabled for all commands)
            if not global_enabled:
                return False

        # Second check: Is there a command-specific override?
        command_section = enabled_etx_codes.get(command_name, {})
        if etx_key in command_section:
            # Command-specific setting overrides global
            return bool(command_section.get(etx_key, True))

        # Third check: If command-specific not found, check global again for explicit True
        if etx_key in global_section:
            return bool(global_section.get(etx_key, True))

        # Default to True if not configured anywhere (backward compatibility)
        return True

    except (KeyError, TypeError, AttributeError):
        # If any key is missing or config is malformed, default to True
        logging.debug(f"ETX enabled status not found for {command_name}.{etx_key} - defaulting to True")
        return True

# ------------------------------------------------------------------------------
# Baumer camera enumeration and utilities
# ------------------------------------------------------------------------------
def list_baumer_cameras(cti_path: str = None):
    """
    List all available Baumer cameras using Harvester/GenTL.
    
    Args:
        cti_path: Path to the GenTL CTI file (e.g., GeniCam.cti)
                 If None, Harvester will attempt auto-discovery
    
    Returns:
        List of device info dictionaries with 'index', 'name', and 'model'
    """
    devices = []
    try:
        from harvesters.core import Harvester
        
        h = Harvester()
        if cti_path and os.path.exists(cti_path):
            h.add_file(cti_path)
            logging.info(f"📷 Loaded Baumer CTI: {cti_path}")
        h.update()
        
        for idx, dev_info in enumerate(h.device_info_list):
            device_dict = {
                'index': idx,
                'name': getattr(dev_info, 'display_name', f'Camera {idx}'),
                'model': getattr(dev_info, 'model', 'Unknown'),
                'serial': getattr(dev_info, 'serial_number', 'N/A')
            }
            devices.append(device_dict)
            logging.info(f"📷 Baumer device {idx}: {device_dict['name']} ({device_dict['model']})")
        
        h.reset()
        
    except ImportError:
        logging.warning("📷 Baumer support requires 'harvesters' package: pip install harvesters")
    except Exception as e:
        logging.error(f"📷 Error listing Baumer cameras: {e}")
    
    return devices