#!/usr/bin/env python3
"""
Test script to verify START_LOT ETX code handling.

ETX Code Mapping (for START_LOT):
  - ETX=0: START_LOT does not use blur-based ETX=2
"""

import sys
sys.path.insert(0, r'c:\Syad\Inking Detection 1\Inking Detection 1')

from inkdot_distance_handler import StartLotCommand


def test_start_lot_etx():
    """Test START_LOT with various blur conditions."""
    
    print("\n" + "="*70)
    print("TEST: START_LOT ETX Code Handling")
    print("="*70)
    
    # Test Command
    test_command = (
        "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 "
        "CMD_TYPE=INSTRUCTION DEVICE_NAME=TESTDEV CMAP_NAME=MAP1 "
        "LOT_NAME=LOT_A INST_NAME=START_LOT"
    )
    
    handler = StartLotCommand()
    
    # TEST 1: Clear image (variance >= 100)
    print("\nTest 1: Clear Image (Laplacian variance = 150.0)")
    print("-" * 70)
    is_valid, ecd, response, msg, etx = handler.process_command(test_command, blur_variance=150.0)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert etx == 0, f"Expected ETX=0 for clear image, got {etx}"
    assert is_valid, "Command should be valid for clear image"
    print("  ✅ PASS: ETX=0 for clear image")
    
    # TEST 2: Blurry image (variance < 100)
    print("\nTest 2: Blurry Image (Laplacian variance = 75.0)")
    print("-" * 70)
    is_valid, ecd, response, msg, etx = handler.process_command(test_command, blur_variance=75.0)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert etx == 0, f"Expected ETX=0 for START_LOT regardless of blur image, got {etx}"
    assert is_valid, "Command should be valid for START_LOT"
    print("  ✅ PASS: ETX=0 for blurry START_LOT image")
    
    # TEST 3: Very blurry image (variance = 10.0)
    print("\nTest 3: Very Blurry Image (Laplacian variance = 10.0)")
    print("-" * 70)
    is_valid, ecd, response, msg, etx = handler.process_command(test_command, blur_variance=10.0)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert etx == 0, f"Expected ETX=0 for START_LOT regardless of blur image, got {etx}"
    print("  ✅ PASS: ETX=0 for very blurry START_LOT image")
    
    # TEST 4: Threshold edge case (exactly 100.0)
    print("\nTest 4: Threshold Edge Case (Laplacian variance = 100.0)")
    print("-" * 70)
    is_valid, ecd, response, msg, etx = handler.process_command(test_command, blur_variance=100.0)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert etx == 0, f"Expected ETX=0 when variance=100.0 (>= threshold), got {etx}"
    print("  ✅ PASS: ETX=0 when variance equals threshold (100.0)")
    
    # TEST 5: No blur variance provided (None)
    print("\nTest 5: No Blur Variance Provided (blur_variance=None)")
    print("-" * 70)
    is_valid, ecd, response, msg, etx = handler.process_command(test_command, blur_variance=None)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert etx == 0, f"Expected ETX=0 when blur_variance=None, got {etx}"
    print("  ✅ PASS: ETX=0 when blur_variance not provided")
    
    # TEST 6: Invalid command (missing DEVICE_NAME) - should still check blur
    print("\nTest 6: Invalid Command (Missing DEVICE_NAME) with Blurry Image")
    print("-" * 70)
    invalid_cmd = (
        "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 "
        "CMD_TYPE=INSTRUCTION DEVICE_NAME= CMAP_NAME=MAP1 "
        "LOT_NAME=LOT_A INST_NAME=START_LOT"
    )
    is_valid, ecd, response, msg, etx = handler.process_command(invalid_cmd, blur_variance=50.0)
    print(f"  is_valid: {is_valid}")
    print(f"  error_code (ECD): {ecd}")
    print(f"  etx_code (ETX): {etx}")
    print(f"  Response: {response}")
    assert not is_valid, "Command should be invalid (missing DEVICE_NAME)"
    assert etx == 0, "ETX should be 0 when command validation fails"
    print("  ✅ PASS: ETX=0 when command validation fails (ECD reflects error)")
    
    print("\n" + "="*70)
    print("ALL TESTS PASSED ✅")
    print("="*70)
    print("\nSummary:")
    print("  • ETX=0 returned for START_LOT regardless of blur variance")
    print("  • ETX=0 returned when blur_variance is None")
    print("  • Validation errors (ECD) are independent of ETX status")
    print()


if __name__ == '__main__':
    test_start_lot_etx()
