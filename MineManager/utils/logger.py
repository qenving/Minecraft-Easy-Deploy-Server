"""
Logging utility for MineManager
Provides centralized logging with file output only (no console spam)
"""

import logging
import os
from datetime import datetime

# Log directory
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")

def get_logger(name: str = "MineManager") -> logging.Logger:
    """Get a configured logger instance."""
    
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.DEBUG)
    
    # NO CONSOLE HANDLER - Silent mode
    # Only log to file
    
    # File Handler
    try:
        if not os.path.exists(LOG_DIR):
            os.makedirs(LOG_DIR)
        
        log_file = os.path.join(LOG_DIR, f"minemanager_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    except Exception:
        # Silently fail if can't create log file
        pass
    
    return logger


# Convenience functions
def log_info(message: str):
    get_logger().info(message)

def log_error(message: str, exc: Exception = None):
    if exc:
        get_logger().error(f"{message}: {exc}", exc_info=True)
    else:
        get_logger().error(message)

def log_debug(message: str):
    get_logger().debug(message)

def log_warning(message: str):
    get_logger().warning(message)
