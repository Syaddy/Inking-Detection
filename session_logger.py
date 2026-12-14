import logging

_client_addr = None

def set_client_address(addr):
    global _client_addr
    _client_addr = addr

def log_connection():
    logger = logging.getLogger('session_logger')
    if _client_addr:
        ip, port = _client_addr
        logger.info(f"[CLIENT_IP]={ip} [CLIENT_PORT]={port}")
    else:
        logger.info("[CLIENT] No address set")

def get_client_address():
    return _client_addr
