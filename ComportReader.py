# ComportReader.py
import serial
import threading
import time
import json
import os
import logging
import re

DIGIT_5_RE = re.compile(r"^\d{5}$")

class ComportReader(threading.Thread):
    """
    Serial protocol:
      - 5 digit string  -> MODEL LOAD trigger (only if Ref1 already set)
      - 'MC'            -> FRAME CAPTURE trigger (allow exactly ONE frame)
    """

    def __init__(self, app, config_path):
        super().__init__(daemon=True)
        self.app = app
        self.stop_flag = False

        # Defaults
        self.port = None
        self.baudrate = 9600

        self._load_config(config_path)

    def _load_config(self, path):
        try:
            if not os.path.exists(path):
                logging.warning("⚠️ config.json not found for ComportReader")
                return

            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)

            serial_cfg = cfg.get("serial", {})
            self.port = serial_cfg.get("port")
            self.baudrate = int(serial_cfg.get("baudrate", 9600))

            logging.info(f"🔌 Serial config: port={self.port}, baud={self.baudrate}")

        except Exception as e:
            logging.exception("Failed loading serial config: %s", e)

    def run(self):
        if not self.port:
            logging.warning("⚠️ Serial port NOT configured. ComportReader disabled.")
            return

        try:
            ser = serial.Serial(self.port, self.baudrate, timeout=0.1)
            logging.info("✅ Serial port opened")

        except Exception as e:
            logging.exception("❌ Failed to open serial port: %s", e)
            return

        buffer = ""

        while not self.stop_flag:
            try:
                if ser.in_waiting:
                    chunk = ser.read(ser.in_waiting).decode(errors="ignore")
                    buffer += chunk

                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        self._handle_line(line.strip())

                time.sleep(0.01)

            except Exception as e:
                logging.exception("Serial read error: %s", e)
                time.sleep(0.5)

        try:
            ser.close()
        except Exception:
            pass

        logging.info("🛑 ComportReader stopped")

    def _handle_line(self, line: str):
        if not line:
            return

        logging.info(f"📨 Serial RX: '{line}'")

        # ───────────────────────────────────────────────
        # 1️⃣ MODEL LOAD TRIGGER (5-digit number)
        # ───────────────────────────────────────────────
        if DIGIT_5_RE.fullmatch(line):
            self._trigger_model_load(line)
            return

        # ───────────────────────────────────────────────
        # 2️⃣ FRAME CAPTURE TRIGGER
        # ───────────────────────────────────────────────
        if line.upper() == "MC":
            self._trigger_frame_capture()
            return

    def _trigger_model_load(self, value: str):
        try:
            if self.app.detector is not None:
                logging.info("ℹ️ Model already loaded – ignored")
                return

            if not self.app._saved_ref_box1:
                logging.info("⛔ Ref1 not set – model load ignored")
                return

            logging.info(f"🚀 Serial model load trigger received: {value}")

            # IMPORTANT: run in GUI thread
            self.app._load_model()
            self.app.detector.set_reference_box(self.app._saved_ref_box1)
            self.app.mode_lbl.setText("Mode: Detection")

        except Exception as e:
            logging.exception("Model load trigger failed: %s", e)

    def _trigger_frame_capture(self):
        try:
            if self.app.detector is None:
                logging.info("⛔ Model not loaded – MC ignored")
                return

            logging.info("📸 MC received – allowing ONE detection frame")
            self.app.allow_serial_frame = True

        except Exception as e:
            logging.exception("Frame capture trigger failed: %s", e)

    def stop(self):
        self.stop_flag = True