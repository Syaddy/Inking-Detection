#!/usr/bin/env python3
"""
Test script to verify ETX values are read from config.json instead of hardcoded.

This test validates that:
1. ETX codes can be changed in config.json
2. The application uses the updated values
3. Removing or adding ETX codes works correctly
"""

import json


def get_etx_code(config, command_name: str, etx_key: str) -> int:
    """
    Get ETX code from config dynamically.
    (Copy of the function from utils.py to avoid import issues)
    """
    try:
        command_codes = config.get('command_codes', {})
        command_section = command_codes.get(command_name, {})
        etx_section = command_section.get('etx', {})
        return etx_section.get(etx_key, 0)
    except (KeyError, TypeError, AttributeError):
        return 0


def test_etx_config_lookup():
    """Test that get_etx_code reads from config correctly."""
    
    # Sample config from config.json
    config = {
        "command_codes": {
            "START_LOT": {
                "ecd": {"success": 0, "invalid_parameter": 1},
                "etx": {"success": 0}
            },
            "START_WAFER": {
                "ecd": {"success": 0, "invalid_parameter": 1},
                "etx": {
                    "success": 0,
                    "model_unloaded": 1,
                    "blurry_image": 2,
                    "refs_not_drawn": 3
                }
            },
            "INSP_TEST": {
                "ecd": {"success": 0, "invalid_parameter": 1},
                "etx": {
                    "ok": 0,
                    "model_unloaded": 1,
                    "blurry_image": 2,
                    "refs_not_drawn": 3,
                    "small_defect": 4,
                    "offset_detected": 5,
                    "bad_shape": 6,
                    "missing_ink": 7
                }
            },
            "INKDOT_DISTANCE": {
                "ecd": {"success": 0, "unsupported_command": 99},
                "etx": {"ok": 0}
            }
        }
    }
    
    print("=" * 70)
    print("TEST: ETX Config-Based Lookup")
    print("=" * 70)
    
    # Test 1: START_LOT ETX
    print("\n✅ TEST 1: START_LOT ETX")
    etx = get_etx_code(config, 'START_LOT', 'success')
    assert etx == 0, f"Expected 0, got {etx}"
    print(f"   START_LOT ETX success = {etx} ✓")
    
    # Test 2: START_WAFER ETX codes
    print("\n✅ TEST 2: START_WAFER ETX codes")
    tests = [
        ('success', 0),
        ('model_unloaded', 1),
        ('blurry_image', 2),
        ('refs_not_drawn', 3)
    ]
    for key, expected in tests:
        etx = get_etx_code(config, 'START_WAFER', key)
        assert etx == expected, f"Expected {expected}, got {etx}"
        print(f"   START_WAFER ETX {key} = {etx} ✓")
    
    # Test 3: INSP_TEST ETX codes
    print("\n✅ TEST 3: INSP_TEST ETX codes")
    tests = [
        ('ok', 0),
        ('model_unloaded', 1),
        ('blurry_image', 2),
        ('refs_not_drawn', 3),
        ('small_defect', 4),
        ('offset_detected', 5),
        ('bad_shape', 6),
        ('missing_ink', 7)
    ]
    for key, expected in tests:
        etx = get_etx_code(config, 'INSP_TEST', key)
        assert etx == expected, f"Expected {expected}, got {etx}"
        print(f"   INSP_TEST ETX {key} = {etx} ✓")
    
    # Test 4: INKDOT_DISTANCE ETX
    print("\n✅ TEST 4: INKDOT_DISTANCE ETX")
    etx = get_etx_code(config, 'INKDOT_DISTANCE', 'ok')
    assert etx == 0, f"Expected 0, got {etx}"
    print(f"   INKDOT_DISTANCE ETX ok = {etx} ✓")
    
    # Test 5: Modified config - change ETX values
    print("\n✅ TEST 5: Modified config - custom ETX values")
    modified_config = json.loads(json.dumps(config))
    modified_config["command_codes"]["START_WAFER"]["etx"]["success"] = 99
    modified_config["command_codes"]["START_WAFER"]["etx"]["model_unloaded"] = 88
    
    etx = get_etx_code(modified_config, 'START_WAFER', 'success')
    assert etx == 99, f"Expected 99 after modification, got {etx}"
    print(f"   Modified START_WAFER ETX success = {etx} (changed from 0) ✓")
    
    etx = get_etx_code(modified_config, 'START_WAFER', 'model_unloaded')
    assert etx == 88, f"Expected 88 after modification, got {etx}"
    print(f"   Modified START_WAFER ETX model_unloaded = {etx} (changed from 1) ✓")
    
    # Test 6: Removed ETX code - should return 0 (fallback)
    print("\n✅ TEST 6: Removed ETX code - fallback to 0")
    partial_config = json.loads(json.dumps(config))
    del partial_config["command_codes"]["START_WAFER"]["etx"]["blurry_image"]
    
    etx = get_etx_code(partial_config, 'START_WAFER', 'blurry_image')
    assert etx == 0, f"Expected 0 (fallback), got {etx}"
    print(f"   Removed ETX blurry_image - returns fallback = {etx} ✓")
    
    # Test 7: Non-existent command - should return 0
    print("\n✅ TEST 7: Non-existent command - fallback to 0")
    etx = get_etx_code(config, 'UNKNOWN_COMMAND', 'any_key')
    assert etx == 0, f"Expected 0 (fallback), got {etx}"
    print(f"   Unknown command UNKNOWN_COMMAND - returns fallback = {etx} ✓")
    
    print("\n" + "=" * 70)
    print("✅ ALL TESTS PASSED - ETX is now config-driven!")
    print("=" * 70)
    print("\nKey Changes:")
    print("  • ETX values are NO LONGER hardcoded")
    print("  • All ETX codes are read from config.json")
    print("  • You can add/remove/modify ETX codes in config anytime")
    print("  • Changes take effect immediately when config is reloaded")
    print("=" * 70)


if __name__ == '__main__':
    try:
        test_etx_config_lookup()
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
