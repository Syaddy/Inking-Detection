"""
START_LOT Command Handler for Inking Detection System

Handles incoming START_LOT commands from external software (Mapper.NET).
Parses command format, validates required fields, and sends appropriate ACK response.

Command Format:
    CMD=MACH_CMD MID=<machine_id> TID=<transaction_id> CMD_TYPE=INSTRUCTION 
    DEVICE_NAME=<device> CMAP_NAME=<control_map_name> LOT_NAME=<lot_name> INST_NAME=START_LOT

Response Format:
    CMD=CMD_ACK MID=<machine_id> TID=<transaction_id> DEVICE_NAME=<device> 
    CMAP_NAME=<control_map_name> LOT_NAME=<lot_name> INST_NAME=START_LOT ECD=<code> ETX=0

Error Codes (ECD):
    0: Success (all fields valid)
    1: Empty or missing DEVICE_NAME
    2: Empty or missing CMAP_NAME
    3: Empty or missing LOT_NAME
"""

import re
import logging
from typing import Dict, Tuple, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class StartLotCommand:
    """Parser and handler for START_LOT protocol commands."""
    
    # Error codes mapping
    ECD_SUCCESS = 0
    ECD_MISSING_DEVICE_NAME = 1
    ECD_MISSING_CMAP_NAME = 2
    ECD_MISSING_LOT_NAME = 3
    
    # Required fields for validation
    REQUIRED_FIELDS = {
        'DEVICE_NAME': 'Device name',
        'CMAP_NAME': 'Control map',
        'LOT_NAME': 'Lot name'
    }
    
    def __init__(self, config=None):
        """Initialize the START_LOT command handler.
        
        Args:
            config: Configuration dictionary (optional, used for ETX lookup)
        """
        self.last_command = None
        self.last_response = None
        self.command_history = []
        self.config = config or {}
    
    def parse_command(self, raw_command: str) -> Dict[str, str]:
        """
        Parse START_LOT command string into dictionary.
        
        Args:
            raw_command: Raw command string from external software
            
        Returns:
            Dictionary with parsed key-value pairs
            
        Example:
            >>> cmd = 'CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 ...'
            >>> parsed = parse_command(cmd)
            >>> parsed['DEVICE_NAME']
            'DEVICENAME-SWF'
        """
        parsed = {}
        
        # Split by space and parse KEY=VALUE pairs
        parts = raw_command.strip().split()
        
        for part in parts:
            if '=' in part:
                key, value = part.split('=', 1)
                parsed[key.strip()] = value.strip()
        
        return parsed
    
    def validate_command(self, parsed_cmd: Dict[str, str]) -> Tuple[bool, int, list]:
        """
        Validate required fields in parsed command.
        
        Args:
            parsed_cmd: Dictionary of parsed command fields
            
        Returns:
            Tuple of (is_valid: bool, error_code: int, missing_fields: list)
        """
        missing_fields = []
        error_code = self.ECD_SUCCESS
        
        # Check DEVICE_NAME
        if not parsed_cmd.get('DEVICE_NAME', '').strip():
            missing_fields.append('DEVICE_NAME')
            error_code = self.ECD_MISSING_DEVICE_NAME
        
        # Check CMAP_NAME
        if not parsed_cmd.get('CMAP_NAME', '').strip():
            missing_fields.append('CMAP_NAME')
            # Only override error code if DEVICE_NAME was valid
            if not missing_fields or len(missing_fields) == 1:
                error_code = self.ECD_MISSING_CMAP_NAME
        
        # Check LOT_NAME
        if not parsed_cmd.get('LOT_NAME', '').strip():
            missing_fields.append('LOT_NAME')
            # Set error code if LOT_NAME is first/only issue
            if error_code == self.ECD_SUCCESS or error_code == self.ECD_MISSING_LOT_NAME:
                error_code = self.ECD_MISSING_LOT_NAME
        
        is_valid = (error_code == self.ECD_SUCCESS)
        
        return is_valid, error_code, missing_fields
    
    def build_response(self, parsed_cmd: Dict[str, str], error_code: int) -> str:
        """
        Build CMD_ACK response string with ETX from config.
        
        Args:
            parsed_cmd: Dictionary of parsed command fields
            error_code: Error code to include in response (0 for success)
            
        Returns:
            Formatted response string
            
        Example:
            >>> response = build_response(parsed, 0)
            >>> print(response)
            'CMD=CMD_ACK MID=PROBER-01 TID=202605060659476961 DEVICE_NAME=... ECD=0 ETX=0'
        """
        # Import here to avoid circular dependency
        from utils import get_etx_code
        
        # Get ETX code from config
        etx = get_etx_code(self.config, 'START_LOT', 'success')
        
        # Extract fields, with empty strings as fallback for missing fields
        cmd_ack_parts = [
            f"CMD=CMD_ACK",
            f"MID={parsed_cmd.get('MID', '')}",
            f"TID={parsed_cmd.get('TID', '')}",
            f"DEVICE_NAME={parsed_cmd.get('DEVICE_NAME', '')}",
        ]
        
        # Only include CMAP_NAME if it exists in the original command
        if 'CMAP_NAME' in parsed_cmd:
            cmd_ack_parts.append(f"CMAP_NAME={parsed_cmd.get('CMAP_NAME', '')}")
        
        # Only include LOT_NAME if it exists in the original command
        if 'LOT_NAME' in parsed_cmd:
            cmd_ack_parts.append(f"LOT_NAME={parsed_cmd.get('LOT_NAME', '')}")
        
        # Add fixed fields with config-based ETX
        cmd_ack_parts.extend([
            f"INST_NAME=START_LOT",
            f"ECD={error_code}",
            f"ETX={etx}"
        ])
        
        return " ".join(cmd_ack_parts)
    
    def process_command(self, raw_command: str) -> Tuple[bool, int, str, str]:
        """
        Complete START_LOT command processing pipeline.
        
        Args:
            raw_command: Raw command string from external software
            
        Returns:
            Tuple of:
                - is_valid: bool (True if validation successful)
                - error_code: int (0 for success, 1-3 for errors)
                - response: str (formatted CMD_ACK response)
                - status_message: str (human-readable status for logging)
        """
        # Log incoming command
        timestamp = datetime.now().isoformat()
        logger.info(f"[{timestamp}] Incoming START_LOT command: {raw_command}")
        
        self.last_command = raw_command
        
        # Step 1: Parse command
        try:
            parsed_cmd = self.parse_command(raw_command)
        except Exception as e:
            error_msg = f"Failed to parse command: {e}"
            logger.error(f"{error_msg}")
            return False, 0, "", error_msg
        
        # Step 2: Validate command
        is_valid, error_code, missing_fields = self.validate_command(parsed_cmd)
        
        # Step 3: Build response
        response = self.build_response(parsed_cmd, error_code)
        
        # Step 4: Log validation result
        if is_valid:
            status_msg = "Command validation SUCCESS - All required fields present"
            logger.info(f"{status_msg}")
            logger.info(f"  - DEVICE_NAME: {parsed_cmd.get('DEVICE_NAME')}")
            logger.info(f"  - CMAP_NAME: {parsed_cmd.get('CMAP_NAME')}")
            logger.info(f"  - LOT_NAME: {parsed_cmd.get('LOT_NAME')}")
            logger.info(f"  - MID: {parsed_cmd.get('MID')}")
            logger.info(f"  - TID: {parsed_cmd.get('TID')}")
        else:
            status_msg = f"Command validation FAILED - Missing fields: {missing_fields} (ECD={error_code})"
            logger.warning(status_msg)
            for field in missing_fields:
                logger.warning(f"  Missing: {field}")
        
        # Log outgoing response
        logger.info(f"[{timestamp}] Sending CMD_ACK response: {response}")
        
        # Store in history
        self.command_history.append({
            'timestamp': timestamp,
            'command': raw_command,
            'response': response,
            'valid': is_valid,
            'error_code': error_code,
            'parsed': parsed_cmd
        })
        
        self.last_response = response
        
        return is_valid, error_code, response, status_msg
    
    def get_error_description(self, error_code: int) -> str:
        """
        Get human-readable description of error code.
        
        Args:
            error_code: Error code from response
            
        Returns:
            Description string
        """
        descriptions = {
            0: "Success - Command processed successfully",
            1: "Empty or missing DEVICE_NAME",
            2: "Empty or missing CMAP_NAME",
            3: "Empty or missing LOT_NAME"
        }
        
        return descriptions.get(error_code, f"Unknown error code: {error_code}")
    
    def get_history(self, limit: int = 10) -> list:
        """
        Get command history (most recent N commands).
        
        Args:
            limit: Maximum number of history entries to return
            
        Returns:
            List of command history dictionaries
        """
        return self.command_history[-limit:]
    
    def clear_history(self):
        """Clear command history."""
        self.command_history = []
        logger.info("Command history cleared")
    
    def configure_logging(self, log_file: str = "start_lot_handler.log"):
        """
        Configure logging for START_LOT handler.
        
        Args:
            log_file: Path to log file
        """
        # Remove existing handlers to avoid duplicate console output
        for h in list(logger.handlers):
            logger.removeHandler(h)

        # File handler with full formatting including timestamps (local handler)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(logging.DEBUG)

        logger.addHandler(file_handler)
        logger.setLevel(logging.DEBUG)

        # Allow propagation so root handlers (wafer.log / lot.log) capture messages
        logger.propagate = True


# Singleton instance
_handler_instance = None


def get_handler() -> StartLotCommand:
    """Get or create singleton instance of START_LOT handler."""
    global _handler_instance
    if _handler_instance is None:
        _handler_instance = StartLotCommand()
    return _handler_instance



if __name__ == "__main__":
    # Test the handler
    handler = get_handler()
    handler.configure_logging()
    
    # Test Case 1: Valid command
    print("\n--- Test Case 1: Valid Command ---")
    cmd1 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION DEVICE_NAME=DEVICENAME-SWF CMAP_NAME=CMAP_NAME LOT_NAME=LOT1.1A INST_NAME=START_LOT"
    valid, ecd, response, msg = handler.process_command(cmd1)
    print(f"Valid: {valid}, ECD: {ecd}")
    print(f"Response: {response}")
    print(f"Message: {msg}")
    
    # Test Case 2: Missing CMAP_NAME
    print("\n--- Test Case 2: Missing CMAP_NAME ---")
    cmd2 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION DEVICE_NAME=DEVICENAME-SWF CMAP_NAME= LOT_NAME=LOT1.1A INST_NAME=START_LOT"
    valid, ecd, response, msg = handler.process_command(cmd2)
    print(f"Valid: {valid}, ECD: {ecd}")
    print(f"Response: {response}")
    print(f"Message: {msg}")
    
    # Test Case 3: Missing DEVICE_NAME
    print("\n--- Test Case 3: Missing DEVICE_NAME ---")
    cmd3 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION DEVICE_NAME= LOT_NAME=LOT1.1A INST_NAME=START_LOT"
    valid, ecd, response, msg = handler.process_command(cmd3)
    print(f"Valid: {valid}, ECD: {ecd}")
    print(f"Response: {response}")
    print(f"Message: {msg}")
    
    # Test Case 4: Missing LOT_NAME
    print("\n--- Test Case 4: Missing LOT_NAME ---")
    cmd4 = "CMD=MACH_CMD MID=PROBER-01 TID=202605060659476961 CMD_TYPE=INSTRUCTION DEVICE_NAME=DEVICENAME-SWF CMAP_NAME=CMAP_NAME LOT_NAME= INST_NAME=START_LOT"
    valid, ecd, response, msg = handler.process_command(cmd4)
    print(f"Valid: {valid}, ECD: {ecd}")
    print(f"Response: {response}")
    print(f"Message: {msg}")
    
    print("\n--- Command History ---")
    for i, entry in enumerate(handler.get_history(), 1):
        print(f"{i}. [{entry['timestamp']}] ECD={entry['error_code']} Valid={entry['valid']}")
