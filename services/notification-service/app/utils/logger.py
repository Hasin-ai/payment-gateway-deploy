import logging
import logging.config
import yaml
import os
from pythonjsonlogger import jsonlogger

# Create logger instance
logger = logging.getLogger(__name__)

def setup_logging(default_path='config.yaml', default_level=logging.INFO):
    """
    Setup logging configuration
    """
    path = default_path
    if os.path.exists(path):
        try:
            with open(path, 'rt') as f:
                config = yaml.safe_load(f.read())
                if 'logging' in config:
                    logging.config.dictConfig(config['logging'])
                    logger.info("Logging configured from config.yaml")
                else:
                    _setup_default_logging(default_level)
        except Exception as e:
            print(f'Error in Logging Configuration: {e}')
            print('Using default logging configs')
            _setup_default_logging(default_level)
    else:
        print('Failed to load configuration file. Using default configs')
        _setup_default_logging(default_level)

def _setup_default_logging(level=logging.INFO):
    """Setup default logging configuration"""
    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    
    # Create JSON formatter
    json_formatter = jsonlogger.JsonFormatter(
        fmt='%(asctime)s %(name)s %(levelname)s %(message)s'
    )
    console_handler.setFormatter(json_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    
    # Prevent duplicate logs
    root_logger.propagate = False
