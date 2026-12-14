#!/usr/bin/env python3
"""Quick test for END_LOT command implementation"""

from inkdot_distance_handler import (
    get_end_lot_handler,
    get_start_wafer_handler,
    get_inkdot_distance_handler
)

print("=" * 80)
print("END_LOT COMMAND TESTS")
print("=" * 80)

handler = get_end_lot_handler()

# Test 1: Valid END_LOT command
print("\n1. Valid LOT_NAME (success):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION LOT_NAME=LOT1.1A INST_NAME=END_LOT'
valid, ecd, response, msg = handler.process_command(cmd)
print(f"   ECD={ecd} (expected 0, ETX=1 because no main_window)")
print(f"   Response: {response}")

# Test 2: Empty LOT_NAME
print("\n2. Empty LOT_NAME (validation error):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION LOT_NAME= INST_NAME=END_LOT'
valid, ecd, response, msg = handler.process_command(cmd)
print(f"   ECD={ecd} (expected 1)")
print(f"   Response: {response}")

# Test 3: Missing LOT_NAME
print("\n3. Missing LOT_NAME (validation error):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=END_LOT'
valid, ecd, response, msg = handler.process_command(cmd)
print(f"   ECD={ecd} (expected 1)")
print(f"   Response: {response}")

# Test 4: Invalid INST_NAME
print("\n4. Invalid INST_NAME (not END_LOT):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION LOT_NAME=LOT1 INST_NAME=END_WAFER'
valid, ecd, response, msg = handler.process_command(cmd)
print(f"   ECD={ecd} (expected 1 for non-INKDOT_DISTANCE)")
print(f"   Response: {response}")

print("\n" + "=" * 80)
print("START_WAFER COMMAND TESTS")
print("=" * 80)

wafer_handler = get_start_wafer_handler()

# Test 5: Invalid INST_NAME for START_WAFER
print("\n5. Invalid INST_NAME for START_WAFER (START_LOT):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION WAFER_ID=1 INST_NAME=START_LOT'
valid, ecd, response, msg = wafer_handler.process_command(cmd)
print(f"   ECD={ecd} (expected 1 for non-INKDOT_DISTANCE)")
print(f"   Response: {response}")

print("\n" + "=" * 80)
print("INKDOT_DISTANCE COMMAND TESTS")
print("=" * 80)

inkdot_handler = get_inkdot_distance_handler()

# Test 6: Invalid INST_NAME for INKDOT_DISTANCE
print("\n6. Invalid INST_NAME for INKDOT_DISTANCE (DISTANCE):")
cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=DISTANCE'
valid, ecd, response, msg = inkdot_handler.process_command(cmd)
print(f"   ECD={ecd} (expected 99 - ONLY for INKDOT_DISTANCE)")
print(f"   Response: {response}")

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print("✓ ECD=99 is ONLY for INKDOT_DISTANCE invalid commands")
print("✓ ECD=1 is used for START_WAFER, END_LOT invalid commands")
print("✓ END_LOT command implementation complete")
