#!/usr/bin/env python3
"""
Test script to verify INKDOT_DISTANCE returns correct RESULT value based on CMAP_NAME.

This test simulates:
1. Loading config with result_by_control_map settings
2. Receiving START_LOT command with a CMAP_NAME value
3. Receiving INKDOT_DISTANCE command
4. Verifying that the RESULT field matches the config mapping for that CMAP_NAME
"""

import json
import sys

# Test configuration matching config.json
test_config = {
    "tink_id": "TINK04",
    "inkdot_distance": {
        "result_by_control_map": {
            "FETCS42": 1,
            "default": 0,
            "FETAD77": 2,
            "FETBH36": 3
        }
    }
}

def test_inkdot_distance_with_ctrl_map():
    """Test INKDOT_DISTANCE command returns correct RESULT based on CMAP_NAME."""
    
    import inkdot_distance_handler
    
    print("=" * 80)
    print("TEST: INKDOT_DISTANCE with CMAP_NAME Mapping")
    print("=" * 80)
    
    # Test cases: (ctrl_map, expected_result)
    test_cases = [
        ("FETCS42", 1),
        ("FETAD77", 2),
        ("FETBH36", 3),
        ("UNKNOWN_MAP", 0),  # Should return default (0)
        (None, 0),  # No CMAP_NAME should return default (0)
    ]
    
    # Configure handler with test config
    inkdot_distance_handler.configure_handler(test_config)
    
    for ctrl_map, expected_result in test_cases:
        print(f"\n{'='*80}")
        print(f"Test Case: CMAP_NAME = {ctrl_map}")
        print(f"Expected RESULT = {expected_result}")
        print(f"{'='*80}")
        
        # Get handler (singleton)
        handler = inkdot_distance_handler.get_inkdot_distance_handler()
        
        # Ensure handler has config
        handler.config = test_config
        
        # Create INKDOT_DISTANCE command
        command = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=INKDOT_DISTANCE"
        
        # Process command with control map
        is_valid, error_code, response, msg = handler.process_command(command, control_map_name=ctrl_map)
        
        print(f"Valid: {is_valid}")
        print(f"Error Code: {error_code}")
        print(f"Response: {response}")
        print(f"Status: {msg}")
        
        # Extract RESULT value from response
        result_value = None
        if "RESULT=" in response:
            parts = response.split()
            for part in parts:
                if part.startswith("RESULT="):
                    result_value = int(part.split("=")[1])
                    break
        
        print(f"Parsed RESULT value: {result_value}")
        
        # Verify result
        if result_value == expected_result:
            print(f"✅ PASS: RESULT = {result_value} (expected {expected_result})")
        else:
            print(f"❌ FAIL: RESULT = {result_value} (expected {expected_result})")
            return False
    
    print("\n" + "=" * 80)
    print("✅ All test cases passed!")
    print("=" * 80)
    return True


def test_start_lot_and_inkdot_distance_flow():
    """Test full flow: START_LOT -> store CMAP_NAME -> INKDOT_DISTANCE uses it."""
    
    import inkdot_distance_handler
    
    print("\n" + "=" * 80)
    print("TEST: START_LOT -> INKDOT_DISTANCE Flow (Simulated)")
    print("=" * 80)
    
    # Configure handler
    inkdot_distance_handler.configure_handler(test_config)
    
    # Simulate: START_LOT command with CMAP_NAME
    start_lot_cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 DEVICE_NAME=DEVICE1 CMAP_NAME=FETBH36 LOT_NAME=LOT1 INST_NAME=START_LOT"
    
    print(f"\n1. START_LOT Command:")
    print(f"   {start_lot_cmd}")
    
    start_lot_handler = inkdot_distance_handler.get_start_lot_handler()
    start_lot_handler.config = test_config
    is_valid, error_code, response, msg, etx = start_lot_handler.process_command(start_lot_cmd)
    
    print(f"   Valid: {is_valid}, ECD: {error_code}")
    print(f"   Response: {response}")
    
    if not is_valid:
        print("❌ START_LOT command failed!")
        return False
    
    # Extract CMAP_NAME from command for later use
    parsed_start_lot = {}
    for part in start_lot_cmd.split():
        if '=' in part:
            k, v = part.split('=', 1)
            parsed_start_lot[k] = v
    
    ctrl_map_from_start_lot = parsed_start_lot.get('CMAP_NAME')
    print(f"   Extracted CMAP_NAME: {ctrl_map_from_start_lot}")
    
    # Simulate: INKDOT_DISTANCE command (with stored CMAP_NAME)
    inkdot_cmd = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476962 CMD_TYPE=INSTRUCTION INST_NAME=INKDOT_DISTANCE"
    
    print(f"\n2. INKDOT_DISTANCE Command:")
    print(f"   {inkdot_cmd}")
    print(f"   Using stored CMAP_NAME: {ctrl_map_from_start_lot}")
    
    inkdot_handler = inkdot_distance_handler.get_inkdot_distance_handler()
    inkdot_handler.config = test_config  # Ensure config is set
    
    is_valid, error_code, response, msg = inkdot_handler.process_command(inkdot_cmd, control_map_name=ctrl_map_from_start_lot)
    
    print(f"   Valid: {is_valid}, ECD: {error_code}")
    print(f"   Response: {response}")
    
    # Extract RESULT value
    result_value = None
    if "RESULT=" in response:
        parts = response.split()
        for part in parts:
            if part.startswith("RESULT="):
                result_value = int(part.split("=")[1])
                break
    
    print(f"   Parsed RESULT value: {result_value}")
    
    # Verify: FETBH36 should map to 3
    expected_result = 3
    if result_value == expected_result:
        print(f"✅ PASS: RESULT = {result_value} (expected {expected_result} for FETBH36)")
        return True
    else:
        print(f"❌ FAIL: RESULT = {result_value} (expected {expected_result} for FETBH36)")
        return False


if __name__ == "__main__":
    try:
        # Test 1: Individual CMAP_NAME mappings
        success1 = test_inkdot_distance_with_ctrl_map()
        
        # Test 2: Full flow
        success2 = test_start_lot_and_inkdot_distance_flow()
        
        if success1 and success2:
            print("\n" + "=" * 80)
            print("✅ ALL TESTS PASSED!")
            print("=" * 80)
            sys.exit(0)
        else:
            print("\n" + "=" * 80)
            print("❌ SOME TESTS FAILED!")
            print("=" * 80)
            sys.exit(1)
    
    except Exception as e:
        print(f"\n❌ Test Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
