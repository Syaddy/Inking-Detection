"""
Mapper Server Handler for IDI (Inking Detection System)
Handles TCP socket communication with Mapper client application.
Mapper connects via IP:Port and sends inspection commands.
"""

import socket
import threading
import logging
import time
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# Try to import START_LOT handler
try:
    from start_lot_handler import get_handler as get_start_lot_handler, configure_logging as configure_start_lot_logging
    START_LOT_AVAILABLE = True
except ImportError:
    START_LOT_AVAILABLE = False
    logger.warning("⚠️ start_lot_handler module not available")

# Try to import INKDOT_DISTANCE handler
try:
    from inkdot_distance_handler import get_handler as get_inkdot_distance_handler, configure_logging as configure_inkdot_distance_logging
    INKDOT_DISTANCE_AVAILABLE = True
except ImportError:
    INKDOT_DISTANCE_AVAILABLE = False
    logger.warning("⚠️ inkdot_distance_handler module not available")


class MapperServer:
    """
    TCP Server to receive inspection commands from Mapper.NET application.
    
    Mapper acts as client, IDI acts as server.
    - Port is fixed in config
    - IP address is configurable
    - Server listens for incoming connections and commands
    """
    
    def __init__(
        self, 
        host: str = "127.0.0.1", 
        port: int = 8000,
        on_command_received: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize Mapper server.
        
        Args:
            host: IP address to bind to (default localhost for testing)
            port: Fixed port number for listening
            on_command_received: Callback function when command is received
        """
        self.host = host
        self.port = port
        self.on_command_received = on_command_received
        
        self.server_socket = None
        self.running = False
        self.server_thread = None
        self.client_sockets = []
        self._lock = threading.Lock()
        
        logger.info(f"✅ MapperServer initialized: {host}:{port}")
    
    def start(self) -> bool:
        """
        Start listening for Mapper connections.
        
        Returns:
            True if server started successfully, False otherwise
        """
        if self.running:
            logger.warning("⚠️ Server already running")
            return False
        
        try:
            # Create socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Bind to port
            self.server_socket.bind((self.host, self.port))
            
            # Listen for connections (max 5 queued)
            self.server_socket.listen(5)
            
            self.running = True
            
            # Start server thread
            self.server_thread = threading.Thread(target=self._run_server, daemon=True)
            self.server_thread.start()
            
            logger.info(f"🚀 MapperServer READY on {self.host}:{self.port}")
            return True
            
        except OSError as e:
            logger.error(f"🚨 Failed to start server: {e}")
            self.running = False
            return False
        except Exception as e:
            logger.error(f"🚨 Unexpected error starting server: {e}")
            self.running = False
            return False
    
    def _run_server(self):
        """Main server loop - accepts connections and handles commands."""
        logger.info("📡 Server thread started, waiting for Mapper connections...")
        
        while self.running:
            try:
                # Accept incoming connection with timeout
                self.server_socket.settimeout(1.0)
                try:
                    client_socket, addr = self.server_socket.accept()
                    logger.info(f"✅ Mapper connected from {addr[0]}:{addr[1]}")
                    
                    # Add to client list and start handler thread
                    with self._lock:
                        self.client_sockets.append(client_socket)
                    
                    handler_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, addr),
                        daemon=True
                    )
                    handler_thread.start()
                    
                except socket.timeout:
                    # Timeout is normal - allows checking self.running flag
                    continue
                    
            except Exception as e:
                if self.running:
                    logger.error(f"🚨 Server error: {e}")
                    time.sleep(0.5)
        
        logger.info("📡 Server thread stopped")
    
    def _handle_client(self, client_socket: socket.socket, addr: tuple):
        """
        Handle individual client connection.
        
        Args:
            client_socket: Connected socket
            addr: Client address (host, port)
        """
        try:
            client_socket.settimeout(5.0)
            
            while self.running:
                try:
                    # Receive data (up to 1024 bytes)
                    data = client_socket.recv(1024)
                    
                    if not data:
                        # Connection closed by client
                        logger.info(f"❌ Mapper {addr[0]} disconnected")
                        break
                    
                    # Decode command
                    command = data.decode('utf-8').strip()
                    logger.info(f"[COMMAND_RECEIVE] Mapper {addr[0]}: '{command}'")
                    
                    # Check if this is a START_LOT command
                    response = self._process_command(command)
                    logger.info(response)
                    
                    # Execute callback if provided (for other command types)
                    if self.on_command_received and 'START_LOT' not in command:
                        try:
                            self.on_command_received(command)
                        except Exception as e:
                            logger.error(f"🚨 Error handling command: {e}")
                    
                    # Send response
                    if response:
                        client_socket.sendall(response.encode('utf-8'))
                    else:
                        # Default ACK if no specific handler
                        ack = "ACK"
                        client_socket.sendall(ack.encode('utf-8'))
                    
                except socket.timeout:
                    # Timeout - client may be idle, continue listening
                    continue
                except Exception as e:
                    logger.error(f"🚨 Client handler error: {e}")
                    break
        
        except Exception as e:
            logger.error(f"🚨 Fatal error in client handler: {e}")
        
        finally:
            try:
                client_socket.close()
                with self._lock:
                    if client_socket in self.client_sockets:
                        self.client_sockets.remove(client_socket)
                logger.info(f"🔌 Connection closed: {addr[0]}:{addr[1]}")
            except Exception as e:
                logger.error(f"🚨 Error closing socket: {e}")
    
    def _process_command(self, command: str, mask_set: str = None) -> Optional[str]:
        """
        Process specific command types (e.g., START_LOT, INKDOT_DISTANCE).
        
        Args:
            command: Raw command string
            mask_set: Optional mask set name for INKDOT_DISTANCE RESULT configuration
            
        Returns:
            Response string if command was handled, None otherwise
        """
        # Check for START_LOT command
        if 'INST_NAME=START_LOT' in command or 'INST_NAME = START_LOT' in command:
            if not START_LOT_AVAILABLE:
                logger.error("🚨 START_LOT handler not available")
                return None
            
            try:
                handler = get_start_lot_handler()
                is_valid, error_code, response, status_msg = handler.process_command(command)
                
                logger.info(f"✅ START_LOT processed: {status_msg}")
                return response
                
            except Exception as e:
                logger.error(f"🚨 Error processing START_LOT command: {e}")
                return None
        
        # Check for INKDOT_DISTANCE command or any INST_NAME with CMD_TYPE=INSTRUCTION
        if 'CMD_TYPE=INSTRUCTION' in command:
            if not INKDOT_DISTANCE_AVAILABLE:
                logger.error("🚨 INKDOT_DISTANCE handler not available")
                return None
            
            try:
                handler = get_inkdot_distance_handler()
                is_valid, error_code, response, status_msg = handler.process_command(command, mask_set=mask_set)
                
                if is_valid:
                    logger.info(f"✅ INKDOT_DISTANCE processed: {status_msg}")
                else:
                    logger.warning(f"⚠️ INKDOT_DISTANCE processed (unsupported): {status_msg}")
                return response
                
            except Exception as e:
                logger.error(f"🚨 Error processing INKDOT_DISTANCE command: {e}")
                return None
        
        return None
    
    def stop(self):
        """Stop the server."""
        if not self.running:
            return
        
        logger.info("⛔ Stopping MapperServer...")
        self.running = False
        
        # Close all client sockets
        with self._lock:
            for sock in self.client_sockets:
                try:
                    sock.close()
                except Exception:
                    pass
            self.client_sockets.clear()
        
        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        
        # Wait for server thread
        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.join(timeout=2.0)
        
        logger.info("✅ MapperServer stopped")
    
    def send_to_all(self, message: str) -> int:
        """
        Send message to all connected clients (for broadcasts).
        
        Args:
            message: Message to send
            
        Returns:
            Number of clients message was sent to
        """
        count = 0
        with self._lock:
            for sock in self.client_sockets[:]:  # Copy list to avoid race
                try:
                    sock.sendall(message.encode('utf-8'))
                    count += 1
                except Exception as e:
                    logger.warning(f"⚠️ Failed to send to client: {e}")
                    try:
                        self.client_sockets.remove(sock)
                    except Exception:
                        pass
        
        if count > 0:
            logger.info(f"📤 Sent to {count} client(s): '{message}'")
        return count
    
    def is_ready(self) -> bool:
        """Check if server is ready and listening."""
        return self.running
    
    def get_status(self) -> dict:
        """Get server status information."""
        with self._lock:
            client_count = len(self.client_sockets)
        
        return {
            "running": self.running,
            "host": self.host,
            "port": self.port,
            "connected_clients": client_count,
            "address": f"{self.host}:{self.port}"
        }


def create_mapper_server_from_config(config: dict, callback: Optional[Callable] = None) -> MapperServer:
    """
    Create MapperServer instance from config dictionary.
    
    Args:
        config: Config dict with 'mapper' section containing 'host' and 'port'
        callback: Optional callback for received commands
        
    Returns:
        MapperServer instance
    """
    mapper_config = config.get("mapper", {})
    host = mapper_config.get("host", "127.0.0.1")
    port = mapper_config.get("port", 8000)
    
    return MapperServer(host=host, port=port, on_command_received=callback)
