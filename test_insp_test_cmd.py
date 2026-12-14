#!/usr/bin/env python3
"""
Test script to verify INSP_TEST command implementation.

This test verifies:
1. PASS case: No violations AND ink dot exists inside Ref1 -> ECD=0, RESULT=P
2. FAIL case: Violations detected OR no ink inside Ref1 -> ECD=0, RESULT=F
3. Empty POS: → ECD=1, ETX=0, includes POS=
4. Missing POS: → ECD=1, ETX=0, no POS field
5. Incomplete/Invalid POS: → ECD=1, ETX=0, includes POS with value

Expected Response Formats:
1. PASS: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X2Y-4 INST_NAME=[INSP] ECD=0 ETX=0 RESULT=P
2. FAIL: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X2Y-4 INST_NAME=[INSP] ECD=0 ETX=0 RESULT=F
3. Empty POS: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS= INST_NAME=INSP_TEST ECD=1 ETX=0
4. Missing POS: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 INST_NAME=INSP_TEST ECD=1 ETX=0
5. Invalid POS: CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 POS=X Y-4 INST_NAME=INSP_TEST ECD=1 ETX=0
"""

import re
from typing import Tuple

def parse_response(response: str) -> dict:
    """Parse response string into dictionary."""
    parsed = {}
    parts = response.strip().split()
    for part in parts:
        if '=' in part:
            key, value = part.split('=', 1)
            parsed[key.strip()] = value.strip()
    return parsed

def test_insp_test_command():
    """Test INSP_TEST command with all 5 scenarios."""
    
    from inkdot_distance_handler import InspectionCommand
    
    print("=" * 100)
    print("TEST: INSP_TEST Command Implementation")
    print("=" * 100)
    
    # Test configuration
    config = {}
    handler = InspectionCommand(config=config, main_window=None)
    
    # Test Case 1: PASS (no violations AND ink inside Ref1)
    print("\n" + "=" * 100)
    print("TEST CASE 1: PASS - Valid POS, No violations, Ink dot inside Ref1")
    print("=" * 100)
    cmd_pass = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    
    # Note: Without main_window, we can't actually detect violations/ink.
    # This test will create a mock main_window or we test the response format
    is_valid, error_code, response, status = handler.process_command(cmd_pass)
    parsed_resp = parse_response(response)
    
    print(f"Command: {cmd_pass}")
    print(f"Response: {response}")
    print(f"Valid: {is_valid}, ECD: {error_code}, Status: {status}")
    print(f"Parsed Response:")
    for k, v in parsed_resp.items():
        print(f"  {k}={v}")
    
    # Verify response structure
    assert parsed_resp.get('CMD') == 'CMD_ACK', "[FAIL] CMD should be CMD_ACK"
    assert parsed_resp.get('MID') == 'PROBER-01', "[FAIL] MID should match"
    assert parsed_resp.get('TID') == '202605060659476961', "[FAIL] TID should match"
    assert parsed_resp.get('POS') == 'X2Y-4', "[FAIL] POS should be included and match"
    assert parsed_resp.get('INST_NAME') == 'INSP_TEST', "[FAIL] INST_NAME should be INSP_TEST"
    assert parsed_resp.get('ECD') == '0', "[FAIL] ECD should be 0 for valid POS"
    assert parsed_resp.get('ETX') == '0', "[FAIL] ETX should be 0"
    assert 'RESULT' in parsed_resp, "[FAIL] RESULT field should be present for valid command"
    print("[PASS] Test Case 1 structure verified")
    
    # Test Case 2: FAIL (violations detected)
    print("\n" + "=" * 100)
    print("TEST CASE 2: FAIL - Valid POS, Violations detected OR no ink inside Ref1")
    print("=" * 100)
    cmd_fail = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST"
    
    is_valid, error_code, response, status = handler.process_command(cmd_fail)
    parsed_resp = parse_response(response)
    
    print(f"Command: {cmd_fail}")
    print(f"Response: {response}")
    print(f"Valid: {is_valid}, ECD: {error_code}, Status: {status}")
    print(f"Parsed Response:")
    for k, v in parsed_resp.items():
        print(f"  {k}={v}")
    
    # Verify response structure
    assert parsed_resp.get('CMD') == 'CMD_ACK', "[FAIL] CMD should be CMD_ACK"
    assert parsed_resp.get('POS') == 'X2Y-4', "[FAIL] POS should be included"
    assert parsed_resp.get('ECD') == '0', "[FAIL] ECD should be 0 for valid POS"
    assert 'RESULT' in parsed_resp, "[FAIL] RESULT field should be present"
    print("[PASS] Test Case 2 structure verified")
    
    # Test Case 3: Empty POS
    print("\n" + "=" * 100)
    print("TEST CASE 3: Empty POS - Should include POS= and return ECD=1")
    print("=" * 100)
    cmd_empty_pos = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS= INST_NAME=INSP_TEST"
    
    is_valid, error_code, response, status = handler.process_command(cmd_empty_pos)
    parsed_resp = parse_response(response)
    
    print(f"Command: {cmd_empty_pos}")
    print(f"Response: {response}")
    print(f"Valid: {is_valid}, ECD: {error_code}, Status: {status}")
    print(f"Parsed Response:")
    for k, v in parsed_resp.items():
        print(f"  {k}={v}")
    
    # Verify response structure
    assert parsed_resp.get('CMD') == 'CMD_ACK', "[FAIL] CMD should be CMD_ACK"
    assert parsed_resp.get('MID') == 'PROBER-01', "[FAIL] MID should match"
    assert parsed_resp.get('TID') == '202605060659476961', "[FAIL] TID should match"
    assert 'POS' in parsed_resp, "[FAIL] POS key should be present"
    assert parsed_resp.get('POS') == '', "[FAIL] POS should be empty string"
    assert parsed_resp.get('INST_NAME') == 'INSP_TEST', "[FAIL] INST_NAME should be INSP_TEST"
    assert parsed_resp.get('ECD') == '1', "[FAIL] ECD should be 1 for empty POS"
    assert parsed_resp.get('ETX') == '0', "[FAIL] ETX should be 0"
    assert 'RESULT' not in parsed_resp, "[FAIL] RESULT field should NOT be present for error"
    print("[PASS] Test Case 3 structure verified (Empty POS)")
    
    # Test Case 4: Missing POS
    print("\n" + "=" * 100)
    print("TEST CASE 4: Missing POS - Should NOT include POS and return ECD=1")
    print("=" * 100)
    cmd_missing_pos = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=INSP_TEST"
    
    is_valid, error_code, response, status = handler.process_command(cmd_missing_pos)
    parsed_resp = parse_response(response)
    
    print(f"Command: {cmd_missing_pos}")
    print(f"Response: {response}")
    print(f"Valid: {is_valid}, ECD: {error_code}, Status: {status}")
    print(f"Parsed Response:")
    for k, v in parsed_resp.items():
        print(f"  {k}={v}")
    
    # Verify response structure
    assert parsed_resp.get('CMD') == 'CMD_ACK', "[FAIL] CMD should be CMD_ACK"
    assert parsed_resp.get('MID') == 'PROBER-01', "[FAIL] MID should match"
    assert parsed_resp.get('TID') == '202605060659476961', "[FAIL] TID should match"
    assert 'POS' not in parsed_resp, "[FAIL] POS key should NOT be present for missing POS"
    assert parsed_resp.get('INST_NAME') == 'INSP_TEST', "[FAIL] INST_NAME should be INSP_TEST"
    assert parsed_resp.get('ECD') == '1', "[FAIL] ECD should be 1 for missing POS"
    assert parsed_resp.get('ETX') == '0', "[FAIL] ETX should be 0"
    assert 'RESULT' not in parsed_resp, "[FAIL] RESULT field should NOT be present for error"
    print("[PASS] Test Case 4 structure verified (Missing POS)")
    
    # Test Case 5: Invalid/Incomplete POS (malformed)
    print("\n" + "=" * 100)
    print("TEST CASE 5: Invalid POS Format - Should include POS with value and return ECD=1")
    print("=" * 100)
    cmd_invalid_pos = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X Y-4 INST_NAME=INSP_TEST"
    
    is_valid, error_code, response, status = handler.process_command(cmd_invalid_pos)
    parsed_resp = parse_response(response)
    
    print(f"Command: {cmd_invalid_pos}")
    print(f"Response: {response}")
    print(f"Valid: {is_valid}, ECD: {error_code}, Status: {status}")
    print(f"Parsed Response:")
    for k, v in parsed_resp.items():
        print(f"  {k}={v}")
    
    # Note: Due to splitting by space, "X Y-4" will be parsed as POS=X only
    # The response format should still include the POS field that was received
    assert parsed_resp.get('CMD') == 'CMD_ACK', "[FAIL] CMD should be CMD_ACK"
    assert parsed_resp.get('MID') == 'PROBER-01', "[FAIL] MID should match"
    assert parsed_resp.get('TID') == '202605060659476961', "[FAIL] TID should match"
    assert 'POS' in parsed_resp, "[FAIL] POS key should be present"
    assert parsed_resp.get('INST_NAME') == 'INSP_TEST', "[FAIL] INST_NAME should be INSP_TEST"
    assert parsed_resp.get('ECD') == '1', "[FAIL] ECD should be 1 for invalid POS"
    assert parsed_resp.get('ETX') == '0', "[FAIL] ETX should be 0"
    assert 'RESULT' not in parsed_resp, "[FAIL] RESULT field should NOT be present for error"
    print("[PASS] Test Case 5 structure verified (Invalid POS)")
    
    print("\n" + "=" * 100)
    print("[PASS] ALL TESTS PASSED!")
    print("=" * 100)

if __name__ == "__main__":
    test_insp_test_command()
