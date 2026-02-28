# utils/model_persistence.py
import os
import joblib
import logging
from pathlib import Path
from typing import Optional, Any

logger = logging.getLogger(__name__)

MODEL_DIR = Path("data/models")

def get_model_path(model_name: str) -> Path:
    """Generate the full path for a model file."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    return MODEL_DIR / f"{model_name}.joblib"

def save_model(model: Any, model_name: str) -> bool:
    """Save a model to disk."""
    try:
        path = get_model_path(model_name)
        joblib.dump(model, path)
        logger.info(f"Model saved successfully to {path}")
        return True
    except Exception as e:
        logger.error(f"Failed to save model {model_name}: {e}")
        return False

def load_model(model_name: str) -> Optional[Any]:
    """Load a model from disk if it exists."""
    path = get_model_path(model_name)
    if path.exists():
        try:
            model = joblib.load(path)
            logger.info(f"Model loaded successfully from {path}")
            return model
        except Exception as e:
            logger.error(f"Failed to load model from {path}: {e}")
    return None

def model_exists(model_name: str) -> bool:
    """Check if a model file exists on disk."""
    return get_model_path(model_name).exists()
