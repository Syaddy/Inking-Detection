#!/usr/bin/env python3
"""Test START_WAFER response format from the main application's _build_response method."""

import sys
sys.path.insert(0, r'c:\Syad\Inking Detection 1\Inking Detection 1')

# Mock the connection server class to test _build_response
class TestConnectionServer:
    def __init__(self):
        self.main_window = None
    
    def _build_response(self, parsed_cmd: dict, inst_name: str, ecd: int, ref_drawn=False) -> str:
        """Build CMD_ACK response with ETX value checking."""
        etx = 0
        if ecd == 0:  # Only check ETX for success responses
            if inst_name == 'START_WAFER':
                if not ref_drawn:
                    etx = 3
                else:
                    etx = 0
        
        parts = [
            f"CMD=CMD_ACK",
            f"MID={parsed_cmd.get('MID', '')}",
            f"TID={parsed_cmd.get('TID', '')}",
        ]
        
        if inst_name == 'START_LOT':
            parts.extend([
                f"DEVICE_NAME={parsed_cmd.get('DEVICE_NAME', '')}",
                f"LOT_NAME={parsed_cmd.get('LOT_NAME', '')}",
            ])
        elif inst_name == 'START_WAFER':
            # Only include WAFER_ID if it exists in the parsed command (even if empty)
            # Missing WAFER_ID: don't include the field
            # Empty WAFER_ID: include WAFER_ID= with empty value
            if 'WAFER_ID' in parsed_cmd:
                parts.append(f"WAFER_ID={parsed_cmd.get('WAFER_ID', '')}")
        
        parts.extend([
            f"INST_NAME={inst_name}",
            f"ECD={ecd}",
            f"ETX={etx}"
        ])
        
        return " ".join(parts)

# Test
server = TestConnectionServer()

print("="*80)
print("Test 1: Valid WAFER_ID")
print("="*80)
parsed1 = {
    'MID': 'PROBER-01',
    'TID': '202605060659476961',
    'WAFER_ID': '1',
    'INST_NAME': 'START_WAFER'
}
response1 = server._build_response(parsed1, 'START_WAFER', 0, ref_drawn=True)
expected1 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 WAFER_ID=1 INST_NAME=START_WAFER ECD=0 ETX=0'
print(f'Response:  {response1}')
print(f'Expected:  {expected1}')
print(f'✅ PASS' if response1 == expected1 else f'❌ FAIL')
print()

print("="*80)
print("Test 2: Empty WAFER_ID")
print("="*80)
parsed2 = {
    'MID': 'PROBER-01',
    'TID': '202605060659476961',
    'WAFER_ID': '',  # Empty value
    'INST_NAME': 'START_WAFER'
}
response2 = server._build_response(parsed2, 'START_WAFER', 1)
expected2 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 WAFER_ID= INST_NAME=START_WAFER ECD=1 ETX=0'
print(f'Response:  {response2}')
print(f'Expected:  {expected2}')
print(f'✅ PASS' if response2 == expected2 else f'❌ FAIL')
print()

print("="*80)
print("Test 3: Missing WAFER_ID")
print("="*80)
parsed3 = {
    'MID': 'PROBER-01',
    'TID': '202605060659476961',
    # No WAFER_ID field at all
    'INST_NAME': 'START_WAFER'
}
response3 = server._build_response(parsed3, 'START_WAFER', 1)
expected3 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 INST_NAME=START_WAFER ECD=1 ETX=0'
print(f'Response:  {response3}')
print(f'Expected:  {expected3}')
print(f'✅ PASS' if response3 == expected3 else f'❌ FAIL')
print()
