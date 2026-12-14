import cv2
import threading
import time
import logging

class CameraThread:
    def __init__(self, cfg):
        self.backend = str(cfg.get("backend", "opencv")).lower()
        self.camera_index = cfg.get("index", 0)
        self.width = cfg.get("width")
        self.height = cfg.get("height")
        self.fps = cfg.get("fps")
        self.timeout_ms = cfg.get("timeout_ms", 1000)

        self.frame = None
        self.running = True
        self.lock = threading.Lock()
        self.last_frame_timestamp = 0.0

        self._use_baumer = False
        self.cap = None
        
        logging.info(f"📷 [Camera] Initializing camera: backend={self.backend}, index={self.camera_index}, resolution={self.width}x{self.height}, fps={self.fps}")

        if self.backend == "baumer":
            try:
                from baumer_camera import BaumerCapture

                cti = cfg.get("cti_path")
                self.cap = BaumerCapture(device_index=self.camera_index, cti_path=cti, timeout_ms=self.timeout_ms)
                started = self.cap.start_acquisition()
                if not started:
                    logging.warning("BaumerCapture failed to start, falling back to OpenCV")
                    try:
                        self.cap.release()
                    except Exception:
                        pass
                    self._init_opencv()
                else:
                    self._use_baumer = True
            except Exception as e:
                logging.exception("Failed to initialize Baumer backend: %s. Falling back to OpenCV", e)
                self._init_opencv()
        else:
            self._init_opencv()

        self.thread = threading.Thread(target=self._update_loop, daemon=True)
        self.thread.start()

    def _init_opencv(self):
        logging.info(f"📷 [Camera] Opening OpenCV VideoCapture on index {self.camera_index}")
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            logging.error(
                f"❌ [Camera] Failed to open camera at index {self.camera_index}. "
                "Check the camera connection, camera index, or change the backend to 'opencv' with a valid device."
            )
        else:
            logging.info(f"✅ [Camera] OpenCV VideoCapture opened successfully")
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        if self.width is not None:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, int(self.width))
        if self.height is not None:
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(self.height))
        if self.fps is not None and float(self.fps) > 0:
            self.cap.set(cv2.CAP_PROP_FPS, float(self.fps))
        self._use_baumer = False

    def _update_loop(self):
        # Capture frames at maximum speed
        frame_count = 0
        error_count = 0
        last_log_time = time.time()
        
        logging.info("📷 [Camera] Frame capture loop started")
        
        while self.running:
            try:
                if self._use_baumer:
                    ret, frame = self.cap.read()
                else:
                    ret, frame = self.cap.read()
                if ret and frame is not None:
                    # Store latest frame (automatic drop if main thread slow)
                    with self.lock:
                        self.frame = frame
                        # record approximate capture timestamp (seconds since epoch)
                        try:
                            self.last_frame_timestamp = time.time()
                        except Exception:
                            self.last_frame_timestamp = 0.0
                    
                    frame_count += 1
                    # Log status every 5 seconds
                    if time.time() - last_log_time >= 5.0:
                        logging.info(f"📷 [Camera] Frames captured: {frame_count}, Frame shape: {frame.shape}")
                        last_log_time = time.time()
                else:
                    error_count += 1
                    if error_count % 30 == 0:  # Log every 30 failed reads
                        logging.warning(f"⚠️ [Camera] Frame read failed (ret={ret}), error count: {error_count}")
                    # small sleep to avoid tight loop on failures
                    time.sleep(0.001)
            except Exception as e:
                error_count += 1
                if error_count % 10 == 1:  # Log first occurrence and every 10th
                    logging.warning(f"⚠️ [Camera] Exception in capture loop (count={error_count}): {e}")
                time.sleep(0.01)

    def get_frame(self):
        with self.lock:
            if self.frame is None:
                return None
            try:
                return self.frame.copy()
            except Exception as e:
                logging.warning(f"⚠️ [Camera] Error copying frame: {e}")
                return None

    def stop(self):
        # Stop capture and release resources
        self.running = False
        try:
            self.thread.join(timeout=1.0)
        except Exception:
            pass
        try:
            if self._use_baumer and hasattr(self.cap, "release"):
                try:
                    self.cap.release()
                except Exception:
                    pass
            elif self.cap is not None:
                try:
                    self.cap.release()
                except Exception:
                    pass
        except Exception:
            pass