#!/usr/bin/env python3
"""
Test script for ETX codes (Extended Status) in INSP_TEST and INSP_SKIP commands.

Tests the three ETX scenarios:
- ETX=0: Normal operation
- ETX=1: Model suddenly unloaded
- ETX=2: Blurry image
- ETX=3: Both reference boxes not drawn
"""

import sys
from unittest.mock import Mock
from inkdot_distance_handler import InspectionCommand


def test_etx_zero_normal():
    """Test ETX=0 when everything is normal."""
    print("\n=== Test ETX=0 (Normal Operation) ===")
    
    # Create mock MainWindow with all systems OK
    mock_window = Mock()
    mock_window.detector = Mock()  # Model is loaded
    mock_window._last_blur_variance = 150.0  # Not blurry (>= 100)
    mock_window._saved_ref_box1 = (10, 10, 100, 100)  # Ref1 is drawn

    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    # Test INSP_TEST
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Command: {cmd}")
    print(f"Response: {response}")
    print(f"Expected ETX: 0")
    assert "ETX=0" in response, f"Expected ETX=0 in response, got: {response}"
    print("✅ ETX=0 test passed")


def test_etx_one_model_unloaded():
    """Test ETX=1 when model is suddenly unloaded."""
    print("\n=== Test ETX=1 (Model Unloaded) ===")
    
    # Create mock MainWindow with model unloaded
    mock_window = Mock()
    mock_window.detector = None  # Model is NOT loaded (unloaded)
    mock_window._saved_ref_box1 = (10, 10, 100, 100)

    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Command: {cmd}")
    print(f"Response: {response}")
    print(f"Expected ETX: 1")
    assert "ETX=1" in response, f"Expected ETX=1 in response, got: {response}"
    print("✅ ETX=1 test passed")


def test_etx_two_blurry_image():
    """Test ETX=2 when image is blurry (variance < 100)."""
    print("\n=== Test ETX=2 (Blurry Image) ===")
    
    # Create mock MainWindow with blurry image
    mock_window = Mock()
    mock_window.detector = Mock()  # Model is loaded
    mock_window._last_blur_variance = 75.0  # Blurry (< 100)
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Command: {cmd}")
    print(f"Response: {response}")
    print(f"Expected ETX: 2")
    assert "ETX=2" in response, f"Expected ETX=2 in response, got: {response}"
    print("✅ ETX=2 test passed")


def test_etx_three_refs_not_drawn():
    """Test ETX=3 when reference box is not drawn."""
    print("\n=== Test ETX=3 (Ref1 Not Drawn) ===")
    
    # Create mock MainWindow with ref not drawn
    mock_window = Mock()
    mock_window.detector = Mock()  # Model is loaded
    mock_window._last_blur_variance = 150.0  # Not blurry
    mock_window._saved_ref_box1 = None  # Ref1 NOT drawn
    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Command: {cmd}")
    print(f"Response: {response}")
    print(f"Expected ETX: 3")
    assert "ETX=3" in response, f"Expected ETX=3 in response, got: {response}"
    print("✅ ETX=3 test passed")


def test_etx_three_insp_skip():
    """Test ETX=3 with INSP_SKIP command."""
    print("\n=== Test ETX=3 with INSP_SKIP ===")
    
    # Create mock MainWindow with ref not drawn
    mock_window = Mock()
    mock_window.detector = Mock()  # Model is loaded
    mock_window._last_blur_variance = 150.0  # Not blurry
    mock_window._saved_ref_box1 = None  # Ref1 NOT drawn
    mock_window._last_frame_detections = []  # No detections
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_SKIP"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Command: {cmd}")
    print(f"Response: {response}")
    print(f"Expected ETX: 3")
    assert "ETX=3" in response, f"Expected ETX=3 in response, got: {response}"
    print("✅ ETX=3 INSP_SKIP test passed")


def test_response_format():
    """Test that response format is correct with all required fields."""
    print("\n=== Test Response Format ===")
    
    mock_window = Mock()
    mock_window.detector = Mock()
    mock_window._last_blur_variance = 150.0
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    mock_window._saved_ref_box2 = (20, 20, 90, 90)
    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Response: {response}")
    
    # Check for required fields
    required_fields = ["CMD=CMD_ACK", "MID=", "TID=", "POS=", "INST_NAME=", "ECD=", "ETX=", "RESULT="]
    for field in required_fields:
        assert field in response, f"Missing field '{field}' in response: {response}"
    
    print("✅ Response format test passed")
    
    # Print example responses
    print("\nExample Response (ETX=0, RESULT=P):")
    print(f"  {response}")


def test_etx_priority_order():
    """Test that ETX codes are checked in correct priority order: Ref -> Model -> Blur."""
    print("\n=== Test ETX Priority Order ===")
    
    # Scenario: Both refs not drawn AND model unloaded AND blurry
    # Should return ETX=3 (refs not drawn has highest priority)
    mock_window = Mock()
    mock_window.detector = None  # Model is unloaded
    mock_window._last_blur_variance = 50.0  # Blurry
    mock_window._saved_ref_box1 = None  # Ref1 NOT drawn
    mock_window._saved_ref_box2 = None  # Ref2 NOT drawn
    mock_window._last_detection_violations = None
    mock_window._last_frame_detections = [('ink_dot', 0.95, None, None)]
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    
    cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"Response: {response}")
    print(f"Condition: Ref NOT drawn + Model unloaded + Blurry")
    print(f"Expected ETX: 3 (highest priority)")
    assert "ETX=3" in response, f"Expected ETX=3, got: {response}"
    print("✅ Priority order test passed (ETX=3 wins)")
    
    # Scenario: Model unloaded but ref is drawn
    # Should return ETX=1 (model unload)
    mock_window._saved_ref_box1 = (10, 10, 100, 100)
    mock_window._saved_ref_box2 = (20, 20, 90, 90)
    
    handler = InspectionCommand(config={}, main_window=mock_window)
    is_valid, error_code, response, status = handler.process_command(cmd)
    
    print(f"\nResponse: {response}")
    print(f"Condition: Ref drawn + Model unloaded + Blurry")
    print(f"Expected ETX: 1 (model unload)")
    assert "ETX=1" in response, f"Expected ETX=1, got: {response}"
    print("✅ Priority order test passed (ETX=1 wins)")


if __name__ == "__main__":
    try:
        test_etx_zero_normal()
        test_etx_one_model_unloaded()
        test_etx_two_blurry_image()
        test_etx_three_refs_not_drawn()
        test_etx_three_insp_skip()
        test_response_format()
        test_etx_priority_order()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED!")
        print("="*60)
        print("\nETX Code Implementation Summary:")
        print("  ETX=0: Normal operation (no system issues)")
        print("  ETX=1: Model suddenly unloaded")
        print("  ETX=2: Blurry image (Laplacian variance < 100)")
        print("  ETX=3: Reference box not drawn (Ref1)")
        print("\nResponse Format: CMD=CMD_ACK MID=... TID=... POS=... INST_NAME=... ECD=... ETX=... RESULT=...")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
