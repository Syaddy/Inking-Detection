# detection.py
import os
import cv2
import numpy as np
import utils
import torch
import time
import logging
import sys
import warnings

# Suppress PyTorch meshgrid warning (from YOLO model)
warnings.filterwarnings("ignore", message=".*torch.meshgrid.*indexing argument.*")
warnings.filterwarnings(
    "ignore",
    category=UserWarning,
    message=r"torch\.meshgrid:.*indexing argument.*",
)

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except Exception:
    YOLO = None
    ULTRALYTICS_AVAILABLE = False

class Detector:
    def __init__(self, model_path, conf_threshold=None, area_threshold=None, blur_threshold=None, device=None):
        self.model_path = self._resolve_model_path(model_path)
        if not self.model_path or not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model file not found. Tried: {model_path}")

        self.conf_threshold = (float(conf_threshold) / 100.0) if conf_threshold is not None else 0.5
        self.area_threshold = float(area_threshold) if area_threshold is not None else 10.0
        self.blur_threshold = float(blur_threshold) if blur_threshold is not None else 100.0

        logging.info(f"ðŸ”§ Loading YOLO model from: {self.model_path}")

        self.compat_info = {
            "status": "Not checked",
            "device": "N/A",
            "gpu_name": "N/A",
            "compute_capability": "N/A",
            "pytorch_version": str(torch.__version__),
            "pytorch_cuda": str(torch.version.cuda) if torch.version.cuda else "CPU-only",
            "cuda_available": False,
            "kernel_test": "Not tested",
            "reason": "Not checked",
            "details": []
        }

        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"

        logging.info(f"ðŸŽ¯ Device selection: {device}")
        if device == "cuda":
            device = self._check_gpu_compatibility()

        self.device = device
        logging.info(f"âœ… Final device: {self.device}")

        try:
            if not ULTRALYTICS_AVAILABLE:
                raise ImportError("Ultralytics YOLO is not installed")
            if not self.model_path.lower().endswith(".pt"):
                raise ValueError(f"Unsupported model format: {self.model_path}. Expected a Ultralytics YOLO .pt checkpoint.")

            self.model = YOLO(self.model_path)
            try:
                self.model.to(self.device)
            except Exception as device_error:
                logging.warning("Could not move YOLO model to %s: %s", self.device, device_error)
                if self.device != "cpu":
                    self.device = "cpu"
                    self.model.to("cpu")

            self.backend = "ultralytics"
            self.model_names = (
                {int(k): str(v) for k, v in self.model.names.items()}
                if hasattr(self.model, "names") and isinstance(self.model.names, dict)
                else {0: "ink dot", 1: "shape"}
            )
            logging.info(f"âœ… Ultralytics YOLO model loaded successfully: {self.model_path}")
        except Exception as e:
            logging.error(f"âŒ Failed to load Ultralytics YOLO model from {self.model_path}: {e}")
            raise

        self.last_inference_time = 0
        self.min_inference_interval = 2.0
        self.is_cpu_mode = self.device == "cpu"

        self.colors = {
            "ref": (255, 0, 0),
            "ink dot": (0, 255, 0),
            "shape": (0, 255, 0)
        }

        self.ref_box = None
        self.ref_area = 0.0
        self.ref_locked = False

        self.show_grid = True
        self.grid_color = (120, 120, 120)

    @staticmethod
    def _resolve_model_path(model_path):
        if model_path:
            supplied = os.path.normpath(os.path.abspath(os.path.expanduser(str(model_path))))
            if os.path.isfile(supplied):
                return supplied

        project_root = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.normpath(os.path.join(project_root, "models", "my_model.pt")),
        ]

        frozen_root = getattr(sys, "_MEIPASS", None)
        if frozen_root:
            candidates.extend([
                os.path.normpath(os.path.join(frozen_root, "models", "my_model.pt")),
                os.path.normpath(os.path.join(frozen_root, "_internal", "models", "my_model.pt")),
            ])

        if getattr(sys, "frozen", False):
            exe_dir = os.path.dirname(os.path.abspath(sys.executable))
            candidates.extend([
                os.path.normpath(os.path.join(exe_dir, "models", "my_model.pt")),
                os.path.normpath(os.path.join(exe_dir, "_internal", "models", "my_model.pt")),
            ])

        for candidate in candidates:
            if os.path.isfile(candidate):
                return candidate

        return None

    def _check_gpu_compatibility(self):
        """Quick GPU validation with CPU fallback for PyTorch/driver mismatch."""
        try:
            if not torch.cuda.is_available():
                self.compat_info["status"] = "CUDA Not Available"
                self.compat_info["reason"] = "No NVIDIA GPU detected or CUDA runtime not available"
                self.compat_info["details"] = [
                    "GPU drivers not installed or GPU not connected",
                    "System CUDA runtime not found",
                    f"PyTorch {self.compat_info['pytorch_version']} cannot access CUDA"
                ]
                return "cpu"

            self.compat_info["cuda_available"] = True
            gpu_properties = torch.cuda.get_device_properties(0)
            self.compat_info["gpu_name"] = gpu_properties.name
            self.compat_info["compute_capability"] = f"{gpu_properties.major}.{gpu_properties.minor}"
            self.compat_info["device"] = "NVIDIA GPU"

            try:
                x = torch.randn(1, 1).cuda()
                _ = x * 2
                self.compat_info["kernel_test"] = "Success"
                self.compat_info["status"] = "Compatible"
                self.compat_info["reason"] = "GPU kernels loaded successfully"
                return "cuda"
            except RuntimeError as e:
                error_msg = str(e).lower()
                if "kernel image" in error_msg or "no kernel" in error_msg or "cuda error" in error_msg:
                    self.compat_info["status"] = "Kernel Mismatch"
                    self.compat_info["reason"] = "GPU kernel incompatibility detected; falling back to CPU"
                    self.compat_info["details"] = [
                        f"CUDA runtime mismatch: {str(e)[:150]}",
                        "Falling back to CPU mode for safe inference."
                    ]
                    logging.warning(f"GPU Compatibility: {self.compat_info['status']} -> {self.compat_info['reason']}")
                    return "cpu"
                raise
        except Exception as e:
            self.compat_info["status"] = "Error Checking Compatibility"
            self.compat_info["reason"] = str(e)[:100]
            self.compat_info["details"] = [f"Exception: {str(e)[:200]}"]
            logging.warning(f"Error checking GPU: {str(e)}")
            return "cpu"

    def get_compat_info(self):
        """Get detailed GPU compatibility information for UI display."""
        return self.compat_info

    def set_reference_box(self, box):
        if not box or len(box) != 4:
            return False
        x1, y1, x2, y2 = map(int, box)
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        if (x2 - x1) <= 2 or (y2 - y1) <= 2:
            return False

        self.ref_box = (x1, y1, x2, y2)
        self.ref_area = float((x2 - x1) * (y2 - y1))
        self.ref_locked = True
        return True

    def clear_reference(self):
        self.ref_box = None
        self.ref_area = 0.0
        self.ref_locked = False

    def reset_reference(self):
        self.clear_reference()

    def set_thresholds(self, conf_threshold=None, area_threshold=None, blur_threshold=None):
        if conf_threshold is not None:
            self.conf_threshold = float(conf_threshold) / 100.0
        if area_threshold is not None:
            self.area_threshold = float(area_threshold)
        if blur_threshold is not None:
            self.blur_threshold = float(blur_threshold)

    def set_show_grid(self, show: bool):
        self.show_grid = bool(show)

    def set_grid_color(self, color):
        """Set grid color for Die Count mode or other modes.
        
        Args:
            color: Tuple (B, G, R) BGR color for grid lines.
                   Example: (255, 0, 0) for blue, (0, 0, 255) for red
        """
        self.grid_color = color

    # ------------------ Grid Drawing ------------------
    def get_greyscale_intensity_range(self, frame, x1, y1, x2, y2):
        """Calculate the min and max greyscale intensity percentage within a bounding box.
        
        Args:
            frame: BGR image
            x1, y1, x2, y2: Bounding box coordinates
            
        Returns:
            Tuple of (min_intensity_pct, max_intensity_pct) where 0%=white, 100%=black
        """
        try:
            if frame is None or len(frame.shape) < 2:
                return None, None
            
            # Extract ROI and convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
            roi = gray[y1:y2, x1:x2]
            
            if roi.size == 0:
                return None, None
            
            # Get min/max pixel values (0-255)
            min_val = int(roi.min())
            max_val = int(roi.max())
            
            # Convert to percentage (0=white/255, 100=black/0)
            min_pct = int(100 * (255 - max_val) / 255.0)  # Inverted: higher value = darker = higher %
            max_pct = int(100 * (255 - min_val) / 255.0)
            
            return min_pct, max_pct
        except Exception as e:
            logging.debug(f"Error calculating greyscale intensity range: {e}")
            return None, None

    def _draw_grid(self, img, thickness=1, alpha=0.35):
        if not (self.ref_locked and self.ref_box):
            return

        h, w = img.shape[:2]
        x1, y1, x2, y2 = self.ref_box

        cell_w = max(1, x2 - x1)
        cell_h = max(1, y2 - y1)

        gx = x1
        while gx - cell_w >= 0:
            gx -= cell_w

        gy = y1
        while gy - cell_h >= 0:
            gy -= cell_h

        overlay = img.copy()

        # Vertical lines
        x = gx
        while x < w:
            cv2.line(overlay, (x,0), (x,h), self.grid_color, thickness, cv2.LINE_AA)
            x += cell_w

        # Horizontal lines
        y = gy
        while y < h:
            cv2.line(overlay, (0,y), (w,y), self.grid_color, thickness, cv2.LINE_AA)
            y += cell_h

        cv2.addWeighted(overlay, alpha, img, 1-alpha, 0, dst=img)

    def _draw_locked_ref(self, img):
        if not self.ref_locked or self.ref_box is None:
            return

        if self.show_grid:
            self._draw_grid(img)

        x1,y1,x2,y2 = self.ref_box
        cv2.rectangle(img, (x1,y1),(x2,y2), self.colors["ref"],1)
        
        # Draw greyscale intensity range label OUTSIDE ref box (above it)
        min_pct, max_pct = self.get_greyscale_intensity_range(img, x1, y1, x2, y2)
        if min_pct is not None and max_pct is not None:
            label = f"{{{min_pct}%-{max_pct}%}}"
            cv2.putText(img, label, (x1, max(y1 - 15, 15)), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, self.colors["ref"], 1)

    def draw_reference_on(self, img):
        if self.ref_locked:
            self._draw_locked_ref(img)
    
    def draw_missing_indicator(self, img, coverage_pct, detected_min_pct, detected_max_pct):
        """Draw missing ink indicator with coverage and greyscale intensity.
        
        Args:
            img: Image to draw on
            coverage_pct: Coverage percentage (0-100)
            detected_min_pct: Detected min intensity percentage
            detected_max_pct: Detected max intensity percentage
        """
        if not self.ref_box:
            return
        
        x1, y1, x2, y2 = self.ref_box
        # Draw at top-left of ref box: "missing X.X% {min%-max%}"
        label = f"missing {coverage_pct:.1f}% {{{detected_min_pct}%-{detected_max_pct}%}}"
        cv2.putText(img, label, (x1, max(y1 - 20, 30)), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

    def process_frame(self, frame, blur_variance=None, return_results=False, force_run=False):

        if frame is None:
            return (None, [], None) if return_results else None

        drawn = frame.copy()

        if not self.ref_locked or self.ref_box is None or self.ref_area <= 0:
            cv2.putText(
                drawn,
                "Click 'Set Reference' then drag a box",
                (10,25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0,165,255),
                2
            )
            return (drawn, [], None) if return_results else drawn

        # Blur too low
        if blur_variance is not None and blur_variance < self.blur_threshold:
            if self.show_grid:
                self._draw_grid(drawn)
            self._draw_locked_ref(drawn)
            return (drawn, [], self.ref_box) if return_results else drawn

        # CPU mode throttling: normal live processing skips inference if too recent.
        # Inspection commands set force_run=True so they always perform a fresh inference.
        if self.is_cpu_mode and not force_run and not return_results:
            current_time = time.time()
            if current_time - self.last_inference_time < self.min_inference_interval:
                if self.show_grid:
                    self._draw_grid(drawn)
                self._draw_locked_ref(drawn)
                cv2.putText(drawn, "CPU: Throttled (processing...)", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 165, 255), 1)
                return (drawn, [], self.ref_box) if return_results else drawn
        if force_run or return_results or not self.is_cpu_mode:
            self.last_inference_time = time.time()

        # Run YOLO inference
        try:
            results = self.model(
                frame,
                device=self.device,
                conf=max(0.05, float(self.conf_threshold)),
                iou=0.45,
                verbose=False,
            )

            boxes = results[0].boxes.xyxy.cpu().numpy()
            scores = results[0].boxes.conf.cpu().numpy()
            classes = results[0].boxes.cls.cpu().numpy()
        except Exception as e:
            logging.error(f"âŒ Inference error: {e}")
            if self.show_grid:
                self._draw_grid(drawn)
            self._draw_locked_ref(drawn)
            cv2.putText(drawn, "Inference Error - See Console", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
            return (drawn, [], self.ref_box) if return_results else drawn

        detections = []

        if self.show_grid:
            self._draw_grid(drawn)

        ref_area = max(1.0, float(self.ref_area))

        # Only process ink dot + shape classes.
        for box, conf, cls_id in zip(boxes, scores, classes):
            try:
                cls_id = int(cls_id)
                cls_name = self.model_names.get(cls_id, "object").lower()
                conf = float(conf)
            except Exception:
                continue

            if conf < 0.05:
                continue

            logging.debug(
                "[DETECTOR] Raw model detection: cls_id=%d cls_name=%s conf=%.4f",
                cls_id, cls_name, conf
            )

            if cls_name not in ["ink dot", "shape"]:
                continue

            x1, y1, x2, y2 = map(int, box)
            H, W = frame.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(W, x2), min(H, y2)

            sub = frame[y1:y2, x1:x2]
            if sub.size == 0:
                continue

            gray = cv2.cvtColor(sub, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (3,3), 0)
            _, thresh = cv2.threshold(
                gray, 0, 255,
                cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )

            color = self.colors["shape"] if cls_name == "shape" else self.colors["ink dot"]

            mbw = max(1, x2 - x1)
            mbh = max(1, y2 - y1)
            area = float(mbw * mbh)
            area_pct = (area / ref_area) * 100.0

            ref_x1, ref_y1, ref_x2, ref_y2 = self.ref_box
            is_offset = (x1 < ref_x1 or x2 > ref_x2 or y1 < ref_y1 or y2 > ref_y2)

            cv2.rectangle(drawn, (x1, y1), (x2, y2), color, 1)
            logging.debug(f"[DETECTOR] Drew {cls_name} box at ({x1},{y1})-({x2},{y2}) color={color} is_offset={is_offset}")

            class_letter = "I" if cls_name == "ink dot" else "S"
            conf_pct = int(conf * 100)
            min_pct, max_pct = self.get_greyscale_intensity_range(frame, x1, y1, x2, y2)
            if min_pct is not None and max_pct is not None:
                label = f"{class_letter} {conf_pct}% {{{min_pct}%-{max_pct}%}}"
            else:
                label = f"{class_letter} {conf_pct}%"
            cv2.putText(drawn, label, (x1, max(y1 - 15, 15)),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1)

            detections.append((cls_name, conf, area_pct, (x1, y1, x2, y2), is_offset))

        # Draw ref box LAST so it appears on top
        self._draw_locked_ref(drawn)

        return (drawn, detections, self.ref_box) if return_results else drawn

    def smoke_test(self, frame=None):
        """Run a small model inference and return the detected box count."""
        if frame is None:
            frame = np.zeros((256, 256, 3), dtype=np.uint8)

        output = self.model(
            frame,
            device=self.device,
            conf=max(0.05, float(self.conf_threshold)),
            iou=0.45,
            verbose=False,
        )

        if isinstance(output, (list, tuple)):
            count = 0
            for result in output:
                boxes = getattr(result, "boxes", None)
                if boxes is not None:
                    count += len(boxes)
            return count

        boxes = getattr(output, "boxes", None)
        return len(boxes) if boxes is not None else 0

