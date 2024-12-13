import logging
import os

DEFAULT_LOG_DIR = "logs"

def configure_logging(log_name: str, log_level=logging.INFO, log_format='[%(funcName)s] %(message)s'):
    """
    Configure a logger with a stream handler (console output).

    Args:
        log_name (str): Name of the logger.
        log_level (int): Logging level (e.g., logging.INFO).
        log_format (str): Format for log messages.

    Returns:
        logging.Logger: Configured logger.
    """
    logger = logging.getLogger(log_name)

    # Check if logger already has handlers to avoid duplicates
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(log_format)
        handler.setFormatter(formatter)
        handler.setLevel(log_level)
        logger.addHandler(handler)

    logger.setLevel(log_level)
    return logger

def add_file_handler(logger, file_path: str, log_level=logging.ERROR):
    """
    Add a file handler to a logger.

    Args:
        logger (logging.Logger): The logger to modify.
        file_path (str): Path to the log file.
        log_level (int): Logging level for the file handler.
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    file_handler = logging.FileHandler(file_path)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(funcName)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)
    logger.addHandler(file_handler)
