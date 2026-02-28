# config/logging_conf.py
import logging
from pathlib import Path


import re

class SensitiveDataFilter(logging.Filter):
    """
    Masks API keys and sensitive tokens in logs.
    Targets OpenAI, DeepSeek, and generic sk- keys.
    """
    def filter(self, record):
        if not isinstance(record.msg, str):
            return True
            
        # Patterns for API keys
        patterns = [
            r'sk-[a-zA-Z0-9]{32,}',           # Generic/OpenAI
            r'DS-[a-zA-Z0-9]{24,}',           # DeepSeek style
            r'AIzaSy[a-zA-Z0-9_-]{33}',      # Google/Gemini
        ]
        
        for p in patterns:
            record.msg = re.sub(p, "[MASKED_KEY]", record.msg)
            
        return True

from typing import Optional

def setup_logging(level=logging.INFO, log_file: Optional[str] = "logs/app.log"):
    """
    Configure root logging for both console and optional file output.
    """
    handlers = [logging.StreamHandler()]

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))

    # Instantiate the security filter
    security_filter = SensitiveDataFilter()
    
    for h in handlers:
        h.addFilter(security_filter)

    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        level=level,
        handlers=handlers,
    )
