#!/usr/bin/env python
"""
Quick test to demonstrate the streamlined logging output.
This simulates the command sequence without running the full GUI.
"""

import sys
import os
from datetime import datetime
import logging

# Setup path
sys.path.insert(0, os.path.dirname(__file__))

# Configure logging to show timestamps like the actual application
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Simulate test commands
test_commands = [
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION DEVICE_NAME=DEVICENAME-SWF CMAP_NAME=CMAP_NAME LOT_NAME=LOT1.1A INST_NAME=START_LOT",
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION INST_NAME=INKDOT_DISTANCE",
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION WAFER_ID=1 INST_NAME=START_WAFER",
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_TEST",
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION POS=X2Y-4 INST_NAME=INSP_SKIP",
    "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION LOT_NAME=LOT1.1A INST_NAME=END_LOT",
]

def log_command_sequence(cmd_num, command):
    """Simulate the streamlined logging output"""
    # Generate response (simplified)
    parts = command.split()
    mid = tid = inst_name = "N/A"
    for part in parts:
        if part.startswith('MID='):
            mid = part.split('=', 1)[1]
        elif part.startswith('TID='):
            tid = part.split('=', 1)[1]
        elif part.startswith('INST_NAME='):
            inst_name = part.split('=', 1)[1]
    
    response = f"CMD=CMD_ACK MID={mid} TID={tid} INST_NAME={inst_name} ECD=0 ETX=0"
    
    # NEW STREAMLINED OUTPUT
    print("=========================================")
    logger.info(f"[COMMAND_SEQUENCE] {inst_name}")
    logger.info(f"[COMMAND_RECEIVE] {command}")
    logger.info(f"[RESPONSE_SENT] {response}")
    print("=========================================\n")

if __name__ == "__main__":
    print("=" * 80)
    print("STREAMLINED COMMAND LOGGING OUTPUT")
    print("=" * 80)
    print()
    
    for i, cmd in enumerate(test_commands, 1):
        log_command_sequence(i, cmd)
