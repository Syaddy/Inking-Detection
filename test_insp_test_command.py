#!/usr/bin/env python3
"""
Test script for INSP_TEST command handling.

This test validates all 5 INSP_TEST scenarios:
1. PASS: Normal command - no violations and ink inside Ref1
2. FAIL: Normal command - violations detected or no ink inside Ref1
3. Empty POS: Empty POS field
4. Missing POS: POS field not present in command
5. Incomplete/Malformed POS: Invalid POS format (e.g., with spaces)

INSP_TEST Pass/Fail Logic:
    PASS: No violations (shape, small, intersect) AND ink dots present inside Ref1
    FAIL: Violations detected OR no ink dots inside Ref1
"""

import sys
import re

# Mock MainWindow for testing
class MockMainWindow:
    """Mock MainWindow for testing inspection commands."""
    
    def __init__(self, violations=None, ink_inside_ref2=True, frame_captured=True):
        self._saved_ref_box1 = (100, 100, 200, 200) if frame_captured else None
        self._violations = violations or {}
        self._ink_inside_ref2 = ink_inside_ref2
        self._frame_captured = frame_captured
        self._current_inspection_cmd = None
        self._inspection_frame_tested = False
        self._inspection_pos = None
    
    def capture_and_test_frame(self):
        """Mock capture and test frame."""
        return {
            'violations': self._violations,
            'detections': self._get_mock_detections(),
            'frame': self._get_mock_frame() if self._frame_captured else None
        }
    
    def _get_mock_detections(self):
        """Get mock detections based on test condition."""
        if self._ink_inside_ref2:
            # Return a mock ink dot inside ref2 area
            return [('ink_dot', 0.95, 0, (130, 130, 170, 170))]
        else:
            # Return no detections
            return []
    
    def _get_mock_frame(self):
        """Get mock frame."""
        import numpy as np
        return np.zeros((480, 640, 3), dtype=np.uint8)


def test_insp_test_scenarios():
    """Test all 5 INSP_TEST command scenarios."""
    
    import inkdot_distance_handler
    
    print("=" * 100)
    print("INSP_TEST COMMAND TEST SUITE")
    print("=" * 100)
    
    # Scenario 1: PASS - Normal command with no violations and ink inside Ref1
    print("\n" + "=" * 100)
    print("SCENARIO 1: PASS - Normal command (no violations, ink inside Ref1)")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X2Y-4 INST_NAME=[INSP] ECD=0 ETX=0 RESULT=P")
    
    cmd1 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    
    # Create mock main window: no violations, ink inside Ref1
    mock_mw1 = MockMainWindow(violations={}, ink_inside_ref2=True, frame_captured=True)
    handler1 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw1)
    
    is_valid1, error_code1, response1, status1 = handler1.process_command(cmd1)
    
    print(f"Received Response: {response1}")
    print(f"Valid: {is_valid1}, ECD: {error_code1}")
    
    # Verify response format
    expected_fields = ['CMD=CMD_ACK', 'MID=PROBER-01', 'TID=202605060659476961', 'POS=X2Y-4', 'INST_NAME=[INSP]', 'ECD=0', 'RESULT=P']
    response_parts = response1.split()
    
    success1 = all(field in response1 for field in expected_fields) and 'RESULT=P' in response1
    
    # Note: ETX value may vary based on system state; accept ETX=0 or higher for success responses
    success1 = success1 and 'ECD=0' in response1 and 'RESULT=P' in response1
    
    # Scenario 2: FAIL - Normal command with violations
    print("\n" + "=" * 100)
    print("SCENARIO 2: FAIL - Normal command (violations detected)")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X2Y-4 INST_NAME=[INSP] ECD=0 ETX=0 RESULT=F")
    
    cmd2 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    
    # Create mock main window: with violations (shape violation)
    mock_mw2 = MockMainWindow(violations={'shapes': [(100, 100, 200, 200)]}, ink_inside_ref2=True, frame_captured=True)
    handler2 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw2)
    
    is_valid2, error_code2, response2, status2 = handler2.process_command(cmd2)
    
    print(f"Received Response: {response2}")
    print(f"Valid: {is_valid2}, ECD: {error_code2}")
    
    success2 = all(field in response2 for field in ['CMD=CMD_ACK', 'MID=PROBER-01', 'POS=X2Y-4', 'INST_NAME=[INSP]', 'ECD=0', 'RESULT=F'])
    print(f"Status: {'✅ PASS' if success2 else '❌ FAIL'}")
    
    # Scenario 3: FAIL - No ink inside Ref1
    print("\n" + "=" * 100)
    print("SCENARIO 3: FAIL - No ink dots inside Ref1")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X2Y-4 INST_NAME=[INSP] ECD=0 ETX=0 RESULT=F")
    
    cmd3 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    
    # Create mock main window: no violations but no ink inside Ref1
    mock_mw3 = MockMainWindow(violations={}, ink_inside_ref2=False, frame_captured=True)
    handler3 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw3)
    
    is_valid3, error_code3, response3, status3 = handler3.process_command(cmd3)
    
    print(f"Received Response: {response3}")
    print(f"Valid: {is_valid3}, ECD: {error_code3}")
    
    success3 = all(field in response3 for field in ['CMD=CMD_ACK', 'MID=PROBER-01', 'POS=X2Y-4', 'INST_NAME=[INSP]', 'ECD=0', 'RESULT=F'])
    print(f"Status: {'✅ PASS' if success3 else '❌ FAIL'}")
    
    # Scenario 4: Empty POS
    print("\n" + "=" * 100)
    print("SCENARIO 4: Invalid - Empty POS field")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS= INST_NAME=INSP_TEST ECD=1 ETX=0")
    
    cmd4 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS= INST_NAME=INSP_TEST"
    
    mock_mw4 = MockMainWindow(violations={}, ink_inside_ref2=True, frame_captured=True)
    handler4 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw4)
    
    is_valid4, error_code4, response4, status4 = handler4.process_command(cmd4)
    
    print(f"Received Response: {response4}")
    print(f"Valid: {is_valid4}, ECD: {error_code4}")
    
    success4 = (error_code4 == 1 and 
                'POS=' in response4 and 
                'INST_NAME=INSP_TEST' in response4 and 
                'ECD=1' in response4)
    print(f"Status: {'✅ PASS' if success4 else '❌ FAIL'}")
    
    # Scenario 5: Missing POS
    print("\n" + "=" * 100)
    print("SCENARIO 5: Invalid - Missing POS field")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 INST_NAME=INSP_TEST ECD=1 ETX=0")
    
    cmd5 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=INSP_TEST"
    
    mock_mw5 = MockMainWindow(violations={}, ink_inside_ref2=True, frame_captured=True)
    handler5 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw5)
    
    is_valid5, error_code5, response5, status5 = handler5.process_command(cmd5)
    
    print(f"Received Response: {response5}")
    print(f"Valid: {is_valid5}, ECD: {error_code5}")
    
    # Should not include POS field in response when POS is missing from command
    success5 = (error_code5 == 1 and 
                'INST_NAME=INSP_TEST' in response5 and 
                'ECD=1' in response5 and
                'POS=' not in response5)
    print(f"Status: {'✅ PASS' if success5 else '❌ FAIL'}")
    
    # Scenario 6: Incomplete/Malformed POS (spaces)
    print("\n" + "=" * 100)
    print("SCENARIO 6: Invalid - Malformed POS (incomplete, with spaces)")
    print("=" * 100)
    print("Expected Response: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X Y-4 INST_NAME=INSP_TEST ECD=1 ETX=0")
    
    # Note: In this case, the space causes the command to be split differently
    # This might be two separate values or parsed as X with trailing Y-4
    cmd6_parts = ["CMD=MACH_CMD", "MID=PROBER-01", "TID=202605060659476961", "CMD_TYPE=INSTRUCTION", "POS=X", "Y-4", "INST_NAME=INSP_TEST"]
    cmd6 = " ".join(cmd6_parts)
    
    mock_mw6 = MockMainWindow(violations={}, ink_inside_ref2=True, frame_captured=True)
    handler6 = inkdot_distance_handler.InspectionCommand(config={}, main_window=mock_mw6)
    
    is_valid6, error_code6, response6, status6 = handler6.process_command(cmd6)
    
    print(f"Received Response: {response6}")
    print(f"Valid: {is_valid6}, ECD: {error_code6}")
    
    # Incomplete POS should be invalid
    success6 = (error_code6 == 1 and 
                'INST_NAME=INSP_TEST' in response6 and 
                'ECD=1' in response6)
    print(f"Status: {'✅ PASS' if success6 else '❌ FAIL'}")
    
    # Summary
    print("\n" + "=" * 100)
    print("TEST SUMMARY")
    print("=" * 100)
    
    all_success = success1 and success2 and success3 and success4 and success5 and success6
    
    results = [
        ("Scenario 1: PASS (valid, no violations, ink inside Ref1)", success1),
        ("Scenario 2: FAIL (valid, violations detected)", success2),
        ("Scenario 3: FAIL (valid, no ink inside Ref1)", success3),
        ("Scenario 4: Invalid (empty POS)", success4),
        ("Scenario 5: Invalid (missing POS)", success5),
        ("Scenario 6: Invalid (malformed POS)", success6),
    ]
    
    for desc, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {desc}")
    
    print("\n" + "=" * 100)
    if all_success:
        print("✅ ALL TESTS PASSED!")
    else:
        print("❌ SOME TESTS FAILED!")
    print("=" * 100)
    
    return all_success


if __name__ == "__main__":
    try:
        success = test_insp_test_scenarios()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
