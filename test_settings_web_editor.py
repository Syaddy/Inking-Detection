import json
import tempfile
from pathlib import Path

from settings_web import (
    build_settings_payload,
    get_field_range_info,
    merge_settings_state,
    save_settings_payload,
)


def test_ensure_config_entry_uses_default_then_keeps_saved_values():
    cfg = {
        "default": {
            "ink_conf_pct": 38.0,
            "detect_shape": True,
            "small_max_pct": 45.0,
        },
        "control_maps": {},
    }

    entry = {"control_map_name": "MASK_X", "detection_controls": dict(cfg["default"])}
    cfg["control_maps"]["MASK_X"] = entry

    assert cfg["control_maps"]["MASK_X"]["detection_controls"]["ink_conf_pct"] == 38.0
    cfg["control_maps"]["MASK_X"]["detection_controls"]["detect_shape"] = False
    assert cfg["control_maps"]["MASK_X"]["detection_controls"]["detect_shape"] is False


def test_field_range_info_handles_common_detection_keys():
    assert get_field_range_info("ink_conf_pct", 50.0) == (0.0, 100.0)
    assert get_field_range_info("small_min_pct", 15.0) == (0.0, 100.0)
    assert get_field_range_info("greyscale_intensity_range", [50.0, 50.0]) == (0.0, 100.0)
    assert get_field_range_info("greyscale_coverage_range", [0.0, 3.0]) == (0.0, 100.0)
    assert get_field_range_info("detect_shape", True) == (None, None)


def test_build_and_save_settings_payload_round_trip():
    cfg = {
        "default": {
            "ink_conf_pct": 30.0,
            "detect_shape": True,
            "reink_intersect_coverage_threshold_pct": 50.0,
            "small_min_pct": 0.0,
        },
        "control_maps": {
            "MASK_A": {
                "detection_controls": {
                    "detect_shape": False,
                    "ink_conf_pct": 42.0,
                    "small_max_pct": 60.0,
                }
            },
            "MASK_B": {
                "detection_controls": {
                    "detect_shape": True,
                    "small_min_pct": 15.0,
                }
            },
        },
    }

    payload = build_settings_payload(cfg)
    assert payload["default"]["detect_shape"] is True
    assert payload["control_maps"]["MASK_A"]["detection_controls"]["detect_shape"] is False

    with tempfile.TemporaryDirectory() as tmpdir:
        cfg_path = Path(tmpdir) / "config.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

        incoming = {
            "default": {
                "ink_conf_pct": "35.5",
                "detect_shape": "false",
                "reink_intersect_coverage_threshold_pct": "45",
                "small_min_pct": "5",
            },
            "control_maps": {
                "MASK_A": {
                    "detection_controls": {
                        "detect_shape": "true",
                        "ink_conf_pct": "48",
                        "small_max_pct": "70",
                    }
                }
            },
        }

        updated = save_settings_payload(cfg_path, incoming)
        assert updated["default"]["ink_conf_pct"] == 35.5
        assert updated["default"]["detect_shape"] is False
        assert updated["default"]["reink_intersect_coverage_threshold_pct"] == 45.0
        assert updated["control_maps"]["MASK_A"]["detection_controls"]["detect_shape"] is True
        assert updated["control_maps"]["MASK_A"]["detection_controls"]["small_max_pct"] == 70.0


def test_merge_settings_state_keeps_new_masksets_during_refresh():
    previous = {
        "default": {"ink_conf_pct": 30.0},
        "control_maps": {
            "MASK_A": {"detection_controls": {"ink_conf_pct": 40.0}},
            "MASK_NEW": {"detection_controls": {"ink_conf_pct": 75.0}},
        },
    }
    refreshed = {
        "default": {"ink_conf_pct": 30.0},
        "control_maps": {
            "MASK_A": {"detection_controls": {"ink_conf_pct": 40.0}},
        },
    }

    merged = merge_settings_state(previous, refreshed)

    assert "MASK_NEW" in merged["control_maps"]
    assert merged["control_maps"]["MASK_NEW"]["detection_controls"]["ink_conf_pct"] == 75.0


def test_save_settings_payload_updates_existing_mask_without_active_session():
    cfg = {
        "default": {"ink_conf_pct": 30.0},
        "control_maps": {"MASK_A": {"detection_controls": {"ink_conf_pct": 40.0}}},
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        cfg_path = Path(tmpdir) / "config.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

        incoming = {
            "active_control_map_name": "MASK_A",
            "control_maps": {
                "MASK_A": {"detection_controls": {"ink_conf_pct": 90.0}}
            }
        }

        updated = save_settings_payload(cfg_path, incoming)
        assert updated["active_control_map_name"] == "MASK_A"
        assert updated["control_maps"]["MASK_A"]["detection_controls"]["ink_conf_pct"] == 90.0
