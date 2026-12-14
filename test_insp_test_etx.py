#!/usr/bin/env python3
"""
Test script to verify INSP_TEST ETX values for system status conditions.

This test verifies that ETX values are correctly set based on:
1. Model unloaded → ETX=1
2. Blurry image → ETX=2
3. Ref1 not drawn → ETX=3
4. Ink dot too small → ETX=4
5. Offset detected → ETX=5
6. Bad shape of ink dot → ETX=6
7. Missing ink dot (no ink inside Ref1) → ETX=7
8. Everything OK → ETX=0
"""

from typing import Dict

def parse_response(response: str) -> dict:
    """Parse response string into dictionary."""
    parsed = {}
    parts = response.strip().split()
    for part in parts:
        if '=' in part:
            key, value = part.split('=', 1)
            parsed[key.strip()] = value.strip()
    return parsed

def test_etx_values():
    """Test INSP_TEST ETX value conditions."""
    
    from inkdot_distance_handler import InspectionCommand
    
    print("=" * 100)
    print("TEST: INSP_TEST ETX Values (System Status Conditions)")
    print("=" * 100)
    
    # Create a mock main_window with various conditions
    class MockMainWindow:
        def __init__(self, has_ink_dots=False, violations=None):
            self.detector = None  # Will test with detector unloaded
            self._last_blur_variance = None
            self._saved_ref_box1 = None
            self._last_violations = {}
            self.has_ink_dots = has_ink_dots
            self.violations = violations or {}
        
        def capture_and_test_frame(self):
            detections = []
            if self.has_ink_dots:
                # Return some fake ink dot detections
                detections = [
                    ('ink_dot', 0.9, 1, (50, 50, 80, 80)),
                ]
            return {
                'violations': self.violations,
                'detections': detections,
                'frame': None
            }
    
    # Test 1: Model Unloaded (ETX=1)
    print("\n" + "=" * 100)
    print("TEST 1: Model Suddenly Unloaded (ETX=1)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=False)
    mock_window.detector = None  # Model unloaded
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '1', "[FAIL] ETX should be 1 when model is unloaded"
    print("[PASS] ETX=1 verified (Model unloaded)")
    
    # Test 2: Blurry Image (ETX=2)
    print("\n" + "=" * 100)
    print("TEST 2: Blurry Image (ETX=2)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=False)
    mock_window.detector = "loaded"  # Model is loaded
    mock_window._last_blur_variance = 50.0  # Blurry (< 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '2', "[FAIL] ETX should be 2 when image is blurry"
    print("[PASS] ETX=2 verified (Blurry image)")
    
    # Test 3: Ref1 Not Drawn (ETX=3)
    print("\n" + "=" * 100)
    print("TEST 3: Ref1 Not Drawn (ETX=3)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=False)
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0  # Clear image
    mock_window._saved_ref_box1 = None  # No ref1

    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '3', "[FAIL] ETX should be 3 when Ref1 not drawn"
    print("[PASS] ETX=3 verified (Ref1 not drawn)")
    
    # Test 4: Ink Dot Too Small (ETX=4)
    print("\n" + "=" * 100)
    print("TEST 4: Ink Dot Too Small (ETX=4)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=True, violations={'small': [(50, 50, 80, 80)]})
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '4', "[FAIL] ETX should be 4 when ink dot too small"
    print("[PASS] ETX=4 verified (Ink dot too small)")
    
    # Test 5: Offset/Intersect Violation (ETX=5)
    print("\n" + "=" * 100)
    print("TEST 5: Offset Detected (Intersect Violation) (ETX=5)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=True, violations={'intersect': [(50, 50, 80, 80)]})
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '5', "[FAIL] ETX should be 5 when offset detected"
    print("[PASS] ETX=5 verified (Offset detected)")
    
    # Test 6: Bad Shape of Ink Dot (ETX=6)
    print("\n" + "=" * 100)
    print("TEST 6: Bad Shape of Ink Dot (Shape Violation) (ETX=6)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=True, violations={'shapes': [(50, 50, 80, 80)]})
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '6', "[FAIL] ETX should be 6 when bad shape detected"
    print("[PASS] ETX=6 verified (Bad shape of ink dot)")
    
    # Test 7: Missing Ink Dot (No ink inside Ref1) (ETX=7)
    print("\n" + "=" * 100)
    print("TEST 7: Missing Ink Dot (No ink inside Ref1) (ETX=7)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=False)  # No ink dots
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0  # Clear
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '7', "[FAIL] ETX should be 7 when no ink inside Ref1"
    print("[PASS] ETX=7 verified (Missing ink dot)")
    
    # Test 8: Everything OK (ETX=0)
    print("\n" + "=" * 100)
    print("TEST 8: Everything OK (ETX=0)")
    print("=" * 100)
    mock_window = MockMainWindow(has_ink_dots=True)  # Has ink dots
    mock_window.detector = "loaded"
    mock_window._last_blur_variance = 150.0  # Clear
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    parsed_resp = parse_response(response)
    
    print(f"Response: {response}")
    print(f"ETX Value: {parsed_resp.get('ETX')}")
    assert parsed_resp.get('ETX') == '0', "[FAIL] ETX should be 0 when everything is OK"
    print("[PASS] ETX=0 verified (Everything OK)")
    
    print("\n" + "=" * 100)
    print("[PASS] ALL ETX TESTS PASSED!")
    print("=" * 100)

if __name__ == "__main__":
    test_etx_values()
