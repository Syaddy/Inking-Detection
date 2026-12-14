#!/usr/bin/env python3
"""Test START_WAFER response format for all three cases."""

from inkdot_distance_handler import StartWaferCommand

handler = StartWaferCommand()

# Test 1: Valid command
cmd1 = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION WAFER_ID=1 INST_NAME=START_WAFER'
is_valid, ecd, response, status = handler.process_command(cmd1)
expected1 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 WAFER_ID=1 INST_NAME=START_WAFER ECD=0 ETX=0'
print('Test 1: Valid WAFER_ID')
print(f'Response: {response}')
print(f'Expected: {expected1}')
print(f'Match: {response == expected1}')
print()

# Test 2: Empty WAFER_ID
cmd2 = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION WAFER_ID= INST_NAME=START_WAFER'
is_valid, ecd, response, status = handler.process_command(cmd2)
expected2 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 WAFER_ID= INST_NAME=START_WAFER ECD=1 ETX=0'
print('Test 2: Empty WAFER_ID')
print(f'Response: {response}')
print(f'Expected: {expected2}')
print(f'Match: {response == expected2}')
print()

# Test 3: Missing WAFER_ID
cmd3 = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=START_WAFER'
is_valid, ecd, response, status = handler.process_command(cmd3)
expected3 = 'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 INST_NAME=START_WAFER ECD=1 ETX=0'
print('Test 3: Missing WAFER_ID')
print(f'Response: {response}')
print(f'Expected: {expected3}')
print(f'Match: {response == expected3}')
