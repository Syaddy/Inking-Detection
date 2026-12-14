"""Baumer camera wrapper using Harvester (GenTL) when available.

Provides a minimal VideoCapture-like class `BaumerCapture` with:
- __init__(device_index=0, cti_path=None)
- start_acquisition()
- read() -> (ret, frame) where frame is BGR NumPy array
- release()

If `harvesters` is not installed, the wrapper will raise ImportError when used.
"""
import logging
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from harvesters.core import Harvester  # noqa: F401


class BaumerCapture:
    def __init__(self, device_index: int = 0, cti_path: str = None, timeout_ms: int = 1000):
        self.device_index = int(device_index or 0)
        self.cti_path = cti_path
        self.timeout_ms = int(timeout_ms)

        # Lazy import Harvester to avoid hard dependency at startup
        try:
            from harvesters.core import Harvester
        except Exception as e:
            logging.error("BaumerCapture requires 'harvesters' package: %s", e)
            raise

        self._Harvester = Harvester
        self.h = None
        self.ia = None
        self.running = False

        self._setup()

    def _setup(self):
        self.h = self._Harvester()
        if self.cti_path:
            self.h.add_file(self.cti_path)
        else:
            # Let Harvester auto-discover if no CTI provided
            pass
        self.h.update()
        device_count = len(self.h.device_info_list)
        if device_count == 0:
            logging.warning(
                "BaumerCapture: no devices found via CTI. Check the GenTL/CTI path or switch camera backend to 'opencv'."
            )
            self.ia = None
            return

        if self.device_index < 0 or self.device_index >= device_count:
            logging.warning(
                "BaumerCapture: requested device index %s, but only %s device(s) found. Falling back to index 0.",
                self.device_index,
                device_count,
            )
            idx = 0
        else:
            idx = self.device_index

        try:
            self.ia = self.h.create(idx)
        except Exception as e:
            logging.warning("BaumerCapture: failed to create device at index %s: %s", idx, e)
            self.ia = None

    def start_acquisition(self):
        try:
            if self.ia is None:
                return False
            self.ia.start()
            self.running = True
            return True
        except Exception as e:
            logging.exception("BaumerCapture start failed: %s", e)
            return False

    def read(self):
        """Fetch a single frame. Returns (ret, bgr_frame).

        Returns (False, None) on timeout or error.
        """
        if not self.running or self.ia is None:
            return False, None
        try:
            with self.ia.fetch(timeout=self.timeout_ms) as buffer:
                component = buffer.payload.components[0]
                data = component.data
                h = component.height
                w = component.width
                nch = getattr(component, 'num_components_per_pixel', None)
                arr = np.asarray(data, dtype=np.uint8)

                if arr.ndim == 1:
                    if nch is None or nch <= 1:
                        arr = arr.reshape(h, w)
                    else:
                        arr = arr.reshape(h, w, nch)
                elif arr.ndim == 2:
                    if nch is not None and nch > 1:
                        arr = arr.reshape(h, w, nch)
                # Convert to BGR for app compatibility
                if nch == 1 or (arr.ndim == 2):
                    import cv2
                    bgr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
                elif nch == 3 or (arr.ndim == 3 and arr.shape[2] == 3):
                    import cv2
                    bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
                else:
                    bgr = arr

                return True, bgr
        except Exception as e:
            logging.debug("BaumerCapture read timeout/exception: %s", e)
            return False, None

    def release(self):
        try:
            if self.ia is not None:
                try:
                    self.ia.stop()
                except Exception:
                    pass
                try:
                    self.ia.destroy()
                except Exception:
                    pass
            if self.h is not None:
                try:
                    self.h.reset()
                except Exception:
                    pass
        finally:
            self.running = False
