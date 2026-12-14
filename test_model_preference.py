import os
import types

from Inking_Detection_1 import MainWindow
from detection import Detector


class FakeSpin:
    def __init__(self, value):
        self._value = value

    def value(self):
        return self._value


class FakeCheck:
    def __init__(self, checked):
        self._checked = checked

    def isChecked(self):
        return self._checked


def test_detection_control_change_is_runtime_only():
    cfg = {
        "default": {"ink_conf_pct": 10},
        "control_maps": {"MASK_A": {"detection_controls": {"ink_conf_pct": 10}}},
    }

    obj = types.SimpleNamespace()
    obj.config = cfg
    obj._current_inspection_mode = "IDI"
    obj.conf_spin = FakeSpin(38.0)
    obj.shape_conf_spin = FakeSpin(30.0)
    obj.blur_spin = FakeSpin(0.0)
    obj.detect_shape_check = FakeCheck(True)
    obj.detect_small_check = FakeCheck(True)
    obj.detect_intersect_check = FakeCheck(True)
    obj.grid_check = FakeCheck(True)
    obj.force_pass_check = FakeCheck(False)
    obj.detect_missing_check = FakeCheck(True)
    obj.missing_timing_spin = FakeSpin(0.2)
    obj.period_inference_spin = FakeSpin(0.2)
    obj.intersect_accept_spin = FakeSpin(50.0)
    obj.reink_coverage_spin = FakeSpin(52.0)
    obj._range_slider_min = 60
    obj._range_slider_max = 100
    obj._coverage_range_min = 0
    obj._coverage_range_max = 3

    before = {"default": cfg["default"].copy(), "control_maps": cfg["control_maps"].copy()}
    MainWindow._on_detection_control_changed(obj, "Ink Dot Confidence")

    assert cfg["default"] == before["default"]
    assert cfg["control_maps"] == before["control_maps"]


def test_detector_prefers_yolo_compat_model():
    project_root = os.path.dirname(os.path.abspath(__file__))
    expected = os.path.normpath(os.path.join(project_root, "models", "my_model.pt"))

    assert os.path.exists(expected)
    assert Detector._resolve_model_path("does_not_exist") == expected


def test_detector_loads_native_ultralytics_checkpoint():
    project_root = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.normpath(os.path.join(project_root, "yolov8n.pt"))

    detector = Detector(model_path, conf_threshold=50.0, area_threshold=10.0, blur_threshold=100.0)

    assert detector.model is not None
    assert detector.model_path == model_path
    assert hasattr(detector.model, "model")


def test_transition_save_rule_for_insp_commands():
    obj = MainWindow.__new__(MainWindow)

    obj._last_insp_command = "INSP_SKIP"
    assert obj._should_save_transition_image("INSP_TEST") is True
    assert obj._should_save_transition_image("INSP_SKIP") is False

    obj._last_insp_command = "INSP_TEST"
    assert obj._should_save_transition_image("INSP_TEST") is False
    assert obj._should_save_transition_image("INSP_SKIP") is False


def test_native_ultralytics_fallback_is_available():
    project_root = os.path.dirname(os.path.abspath(__file__))
    fallback = os.path.normpath(os.path.join(project_root, "yolov8n.pt"))
    assert os.path.isfile(fallback)

