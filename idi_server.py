
import socket
import logging
import threading
import json
import os
from datetime import datetime
import session_logger

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    with open(config_path, 'r') as f:
        return json.load(f)

class ConnectionServer:
    """Handles connections from Mapper.NET and routes commands to proper handlers."""
    
    def __init__(self, config: dict, main_window=None):
        """
        Initialize connection server.
        
        Args:
            config: Configuration dictionary
            main_window: Reference to MainWindow instance for command processing
        """
        self.config = config
        self.main_window = main_window
        self.logger = logging.getLogger('ConnectionServer')
        self._current_control_map_name = None
    
    def _handle_command(self, command: str) -> str:
        """
        Route and handle incoming commands. Routes to appropriate handler.
        
        Args:
            command: Raw command string from Mapper.NET
            
        Returns:
            Response string
        """
        if not self.main_window:
            self.logger.error("❌ Main window reference not set - cannot process command")
            return f"CMD=CMD_ACK INST_NAME=ERROR ECD=99 ETX=0"
        
        # Use main window's _handle_command method which has all the routing logic
        return self.main_window._handle_command(command)


class IDIServer:
    def __init__(self, config):
        mapper_cfg = config.get('mapper', {})
        self.host = mapper_cfg.get('host', '0.0.0.0')
        self.port = mapper_cfg.get('port', 50001)
        self.logger = logging.getLogger('IDIServer')
        # Allow propagation so root handlers (wafer.log / lot.log) can capture messages
        self.logger.propagate = True
        self.logger.setLevel(logging.INFO)
        self.server_socket = None
        self.is_running = False
        self.connection_server = None
        self._setup_logging()

    def _setup_logging(self):
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Create file handler
        handler = logging.FileHandler('idi_server.log')
        handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        
        # Add handler to logger
        self.logger.addHandler(handler)
    
    def set_main_window(self, main_window):
        """Set reference to main window for command processing."""
        if self.connection_server is None:
            self.connection_server = ConnectionServer(self.config, main_window)
        else:
            self.connection_server.main_window = main_window
            self.connection_server.config = self.config
        self.logger.info(f"✅ Main window reference set in IDI Server")

    def start(self):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.is_running = True
            
            self.logger.info(f'IDI Server listening on {self.host}:{self.port}')
            threading.Thread(target=self._accept_clients, daemon=True).start()
        except Exception as e:
            self.logger.error(f'Failed to start IDI Server on {self.host}:{self.port}: {e}')

    def _accept_clients(self):
        while self.is_running:
            try:
                client_socket, addr = self.server_socket.accept()
                threading.Thread(target=self._handle_client, args=(client_socket, addr), daemon=True).start()
            except Exception as e:
                self.logger.error(f'Error accepting client: {e}')

    def _handle_client(self, client_socket, addr):
        try:
            # Log client connection info
            ip, port = addr
            session_logger.set_client_address(addr)
            session_logger.log_connection()
            self.logger.info(f"✅ Client connected from {ip}:{port}")
            
            while True:
                data = client_socket.recv(1024)
                if not data:
                    break
                command = data.decode().strip()
                self.logger.info(f"[COMMAND_RECEIVE] {command}")
                
                # Extract INST_NAME for header
                parts = command.split()
                inst_name = 'UNKNOWN'
                for part in parts:
                    if part.startswith('INST_NAME='):
                        inst_name = part.split('=', 1)[1]
                        break
                
                # Process command and get response
                response = self._process_command(command)
                self.logger.info(response)
                
                # Send response
                client_socket.sendall((response + '\n').encode())
                
        except Exception as e:
            self.logger.error(f'Error handling client {addr}: {e}')
        finally:
            client_socket.close()
            self.logger.info(f"❌ Client disconnected from {addr}")


    def _process_command(self, command: str) -> str:
        """Process command and return acknowledgment."""
        if self.connection_server is None:
            self.logger.error("❌ ConnectionServer not initialized")
            return f"CMD=CMD_ACK INST_NAME=ERROR ECD=99 ETX=0"
        
        # Route through ConnectionServer
        return self.connection_server._handle_command(command)

    def stop(self):
        self.is_running = False
        if self.server_socket:
            self.server_socket.close()

if __name__ == '__main__':
    config = load_config()
    server = IDIServer(config)
    server.start()
    try:
        while True:
            pass  # Keep main thread alive
    except KeyboardInterrupt:
        server.stop()
        server.logger.info('Server stopped.')
