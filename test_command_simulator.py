"""
Test Command Simulator for Inking Detection System

Simulates external command sequences from Mapper.NET for testing:
1. START_LOT (with loop back after END_LOT)
2. INKDOT_LOCATION
3. START_WAFER (multiple wafer IDs: 00, 01)
4. INSP_TEST (respond as fail)
5. INSP_SKIP (respond as pass)
6. START_WAFER (again with wafer_id=01 to test multiple START_WAFER - 7 spaces total)
7. END_LOT (triggers loop back to START_LOT)
"""

import logging
import threading
import time
import json
from datetime import datetime
from typing import Callable, Optional, Dict, List
from inkdot_distance_handler import (
    get_inkdot_distance_handler,
    get_start_wafer_handler,
    get_end_lot_handler,
    process_command
)

logger = logging.getLogger(__name__)


class TestCommandSimulator:
    """Simulates a sequence of commands for testing the Inking Detection system."""
    
    def __init__(self, main_window=None, config: Dict = None):
        """Initialize the test simulator.
        
        Args:
            main_window: Reference to MainWindow instance
            config: Configuration dictionary
        """
        self.main_window = main_window
        self.config = config or {}
        self.is_running = False
        self.thread = None
        self.test_results = []
        self.command_log = []
        
        # Default test values
        self.machine_id = "TEST-MACHINE-001"
        self.lot_name = "TEST_LOT_001"
        self.device_name = "TEST_DEVICE"
        self.wafer_ids = ["00"]  # Single wafer ID for initial START_WAFER
        self.test_loop_count = 1
        self.current_loop = 0
        
        # Transaction ID counter for unique IDs
        self._tid_counter = 1000
    
    def _get_tid(self) -> str:
        """Generate unique transaction ID."""
        self._tid_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"{timestamp}{self._tid_counter}"
    
    def _log_command(self, command: str, response: str, status: str):
        """Log command and response to both logger and command_log list.
        
        Args:
            command: Raw command sent
            response: Raw response received
            status: Status (SUCCESS, FAIL, etc.)
        """
        timestamp = datetime.now().isoformat()
        log_entry = {
            'timestamp': timestamp,
            'command': command,
            'response': response,
            'status': status
        }
        self.command_log.append(log_entry)
        
        # Log to application logger (which writes to wafer.log if handler is attached)
        # Extract INST_NAME for cleaner output
        inst_name = 'UNKNOWN'
        for part in command.split():
            if part.startswith('INST_NAME='):
                inst_name = part.split('=', 1)[1]
                break
        
        # Format timestamp as it appears in the logger output
        now = datetime.now()
        timestamp_ms = now.strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]  # YYYY-MM-DD HH:MM:SS,mmm
        
        # Print separator without logger prefix (will print to console directly)
        print("=========================================")
        # Log command with INST_NAME header
        logger.info(f"[COMMAND_SEQUENCE] {inst_name}")
        # Log command and response with timestamps
        logger.info(f"[COMMAND_RECEIVE] {command}")
        logger.info(f"[RESPONSE_SENT] {response}")
        # Print separator without logger prefix
        print("=========================================\n")
    
    def _execute_command(self, command: str) -> str:
        """Execute a command and return the response.
        
        Args:
            command: Raw command string
            
        Returns:
            Response string
        """
        try:
            # If main_window has a connection_server, use it (it updates UI)
            # Otherwise fall back to process_command
            if self.main_window and hasattr(self.main_window, 'connection_server') and self.main_window.connection_server:
                response = self.main_window.connection_server._handle_command(command)
            else:
                # Determine mask set based on device name
                mask_set = None
                if hasattr(self.main_window, '_current_mask_set'):
                    mask_set = self.main_window._current_mask_set
                
                # Use the smart command dispatcher
                is_valid, error_code, response, status_msg = process_command(command, mask_set)
            
            status = "SUCCESS"
            self._log_command(command, response, status)
            self.test_results.append({
                'command': command,
                'response': response,
                'valid': True,
                'error_code': 0
            })
            
            return response
        except Exception as e:
            error_response = f"ERROR: {str(e)}"
            self._log_command(command, error_response, "ERROR")
            logger.error(f"Failed to execute command: {e}")
            return error_response
    
    def _start_lot_command(self) -> str:
        """Generate and execute START_LOT command."""
        tid = self._get_tid()
        control_map = "DEFAULT_CMAP_NAME"  # Default control map name
        command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION DEVICE_NAME={self.device_name} CMAP_NAME={control_map} LOT_NAME={self.lot_name} INST_NAME=START_LOT"
        
        logger.info(f"\n[START_LOT_COMMAND]")
        logger.info(f"  [TID] {tid}")
        logger.info(f"  [DEVICE_NAME] {self.device_name}")
        logger.info(f"  [CMAP_NAME] {control_map}")
        logger.info(f"  [LOT_NAME] {self.lot_name}")
        
        # Execute actual command
        self._execute_command(command)
        
        return tid
    
    def _inkdot_location_command(self) -> str:
        """Generate and execute INKDOT_LOCATION command."""
        tid = self._get_tid()
        command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION INST_NAME=INKDOT_LOCATION"
        
        logger.info(f"\n[INKDOT_LOCATION_COMMAND]")
        logger.info(f"  [TID] {tid}")
        
        # Execute actual command
        self._execute_command(command)
        
        return tid
    
    def _start_wafer_commands(self) -> List[str]:
        """Generate and execute START_WAFER commands for all wafer IDs.
        
        Returns:
            List of transaction IDs for each wafer
        """
        tids = []
        for wafer_id in self.wafer_ids:
            tid = self._get_tid()
            tids.append(tid)
            
            command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION WAFER_ID={wafer_id} INST_NAME=START_WAFER"
            
            logger.info(f"\n[START_WAFER_COMMAND]")
            logger.info(f"  [TID] {tid}")
            logger.info(f"  [WAFER_ID] {wafer_id}")
            
            # Give small delay between wafer starts
            time.sleep(0.2)
            
            # Execute actual command
            self._execute_command(command)
        
        return tids
    
    def _insp_test_command(self, wafer_id: str, pos: str = "X0Y0", fail: bool = True) -> str:
        """Generate and execute INSP_TEST command.
        
        Args:
            wafer_id: Wafer ID being tested
            pos: Position in grid format (e.g., X0Y0)
            fail: If True, respond as fail; if False, respond as pass
            
        Returns:
            Transaction ID
        """
        tid = self._get_tid()
        command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION POS={pos} INST_NAME=INSP_TEST"
        
        logger.info(f"\n[INSP_TEST_COMMAND]")
        logger.info(f"  [TID] {tid}")
        logger.info(f"  [WAFER_ID] {wafer_id}")
        logger.info(f"  [POS] {pos}")
        logger.info(f"  [EXPECTED_RESULT] {'FAIL' if fail else 'PASS'}")
        
        # Execute command
        self._execute_command(command)
        
        return tid
    
    def _insp_skip_command(self, wafer_id: str, pos: str = "X0Y0", pass_result: bool = True) -> str:
        """Generate and execute INSP_SKIP command.
        
        Args:
            wafer_id: Wafer ID being tested
            pos: Position in grid format (e.g., X0Y0)
            pass_result: If True, respond as pass; if False, respond as fail
            
        Returns:
            Transaction ID
        """
        tid = self._get_tid()
        command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION POS={pos} INST_NAME=INSP_SKIP"
        
        logger.info(f"\n[INSP_SKIP_COMMAND]")
        logger.info(f"  [TID] {tid}")
        logger.info(f"  [WAFER_ID] {wafer_id}")
        logger.info(f"  [POS] {pos}")
        logger.info(f"  [EXPECTED_RESULT] {'PASS' if pass_result else 'FAIL'}")
        
        # Execute command
        self._execute_command(command)
        
        return tid
    
    def _end_lot_command(self) -> str:
        """Generate and execute END_LOT command.
        
        Returns:
            Transaction ID
        """
        tid = self._get_tid()
        command = f"CMD=MACH_CMD MID={self.machine_id} TID={tid} CMD_TYPE=INSTRUCTION LOT_NAME={self.lot_name} INST_NAME=END_LOT"
        
        logger.info(f"\n[END_LOT_COMMAND]")
        logger.info(f"  [TID] {tid}")
        logger.info(f"  [LOT_NAME] {self.lot_name}")
        
        # Execute command
        self._execute_command(command)
        
        return tid
    
    def run_test_sequence(self, loop_count: int = 1, callback: Optional[Callable] = None):
        """Run the complete test sequence.
        
        Sequence:
        1. START_LOT
        2. INKDOT_LOCATION
        3. START_WAFER (wafer_id=00)
        4. INSP_TEST
        5. INSP_SKIP
        6. PLACEHOLDER (empty - to be filled in later)
        7. END_LOT (then loop back to START_LOT if loop_count > 1)
        
        Args:
            loop_count: Number of times to repeat the sequence
            callback: Optional callback function to call after each command
        """
        self.test_loop_count = loop_count
        self.current_loop = 0
        self.is_running = True
        self.test_results = []
        self.command_log = []
        
        def run_sequence():
            try:
                for loop_num in range(1, loop_count + 1):
                    self.current_loop = loop_num
                    
                    logger.info(f"\n{'='*80}")
                    logger.info(f"[TEST_SEQUENCE_START]")
                    logger.info(f"  [LOOP] {loop_num}/{loop_count}")
                    logger.info(f"  [TIMESTAMP] {datetime.now().isoformat()}")
                    logger.info(f"{'='*80}\n")
                    
                    # 1. START_LOT
                    self._start_lot_command()
                    time.sleep(0.5)
                    if callback:
                        callback(f"START_LOT (Loop {loop_num})")
                    
                    # 2. INKDOT_LOCATION
                    self._inkdot_location_command()
                    time.sleep(0.5)
                    if callback:
                        callback(f"INKDOT_LOCATION (Loop {loop_num})")
                    
                    # 3. START_WAFER (for each wafer ID)
                    self._start_wafer_commands()
                    time.sleep(0.5)
                    if callback:
                        callback(f"START_WAFER (Loop {loop_num})")
                    
                    # 4. INSP_TEST for first wafer (respond as fail)
                    if len(self.wafer_ids) > 0:
                        self._insp_test_command(self.wafer_ids[0], "X0Y0", fail=True)
                        time.sleep(0.5)
                        if callback:
                            callback(f"INSP_TEST FAIL (Loop {loop_num})")
                    
                    # 5. INSP_SKIP for second wafer (respond as pass)
                    if len(self.wafer_ids) > 1:
                        self._insp_skip_command(self.wafer_ids[1], "X1Y1", pass_result=True)
                        time.sleep(0.5)
                        if callback:
                            callback(f"INSP_SKIP PASS (Loop {loop_num})")
                    
                    # 6. PLACEHOLDER - Empty command slot (to be filled in later)
                    # ✅ User will add custom command here
                    logger.info(f"\n[PLACEHOLDER_COMMAND_6]")
                    logger.info(f"  [STATUS] Empty slot - ready for custom command")
                    time.sleep(0.5)
                    if callback:
                        callback(f"Placeholder Command 6 (Loop {loop_num})")
                    
                    # 7. END_LOT (will loop back if loop_count > current_loop)
                    self._end_lot_command()
                    time.sleep(0.5)
                    
                    if loop_num < loop_count:
                        logger.info(f"\n[TEST_SEQUENCE_LOOP_COMPLETE]")
                        logger.info(f"  [LOOP] {loop_num} completed, starting loop {loop_num + 1}...\n")
                        if callback:
                            callback(f"Loop {loop_num} complete, starting loop {loop_num + 1}...")
                        time.sleep(1.0)  # Delay between loops
                    else:
                        logger.info(f"\n[TEST_SEQUENCE_COMPLETE]")
                        logger.info(f"  [TOTAL_LOOPS] {loop_count}")
                        logger.info(f"  [TOTAL_COMMANDS] {len(self.command_log)}")
                        logger.info(f"  [TIMESTAMP] {datetime.now().isoformat()}")
                        logger.info(f"{'='*80}\n")
                        if callback:
                            callback(f"Test sequence complete! Total loops: {loop_count}")
                
                self.is_running = False
            except Exception as e:
                logger.error(f"Test sequence error: {e}")
                self.is_running = False
                if callback:
                    callback(f"ERROR: {str(e)}")
        
        # Start in background thread
        self.thread = threading.Thread(target=run_sequence, daemon=True)
        self.thread.start()

    def run_command_sequence(self, commands: List[str], callback: Optional[Callable] = None, delay: float = 0.5):
        """Run a custom sequence of raw commands.

        Args:
            commands: Raw command strings to execute in order.
            callback: Optional callback function to call after each command.
            delay: Delay in seconds between commands.
        """
        self.is_running = True
        self.test_results = []
        self.command_log = []

        def run_sequence():
            try:
                for index, command in enumerate(commands, start=1):
                    if not self.is_running:
                        logger.info("[COMMAND_SEQUENCE_ABORTED] User stopped the command sequence")
                        break
                    self._execute_command(command)
                    if callback:
                        callback(f"Command {index}/{len(commands)}")
                    time.sleep(delay)

                if self.is_running:
                    if callback:
                        callback("Command sequence complete")
            except Exception as e:
                logger.error(f"Command sequence error: {e}")
                if callback:
                    callback(f"ERROR: {str(e)}")
            finally:
                self.is_running = False

        self.thread = threading.Thread(target=run_sequence, daemon=True)
        self.thread.start()

    def stop_test(self):
        """Stop the running test sequence."""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("[TEST_STOPPED] Test sequence was stopped by user")
    
    def get_results(self) -> Dict:
        """Get test results summary.
        
        Returns:
            Dictionary with test statistics and command log
        """
        return {
            'total_commands': len(self.command_log),
            'total_results': len(self.test_results),
            'successful': sum(1 for r in self.test_results if r['valid']),
            'failed': sum(1 for r in self.test_results if not r['valid']),
            'command_log': self.command_log,
            'test_results': self.test_results
        }
    
    def print_results(self):
        """Print test results summary."""
        results = self.get_results()
        logger.info(f"\n[TEST_RESULTS_SUMMARY]")
        logger.info(f"  [TOTAL_COMMANDS] {results['total_commands']}")
        logger.info(f"  [SUCCESSFUL] {results['successful']}")
        logger.info(f"  [FAILED] {results['failed']}")
        logger.info(f"  [COMMANDS_EXECUTED] {results['total_results']}")
        logger.info(f"{'='*80}\n")
