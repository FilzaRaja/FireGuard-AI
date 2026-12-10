"""
Download YOLOv8n model weights.
Run this if models/yolov8n.pt is missing.
"""

import os
import sys
from pathlib import Path

try:
    from ultralytics import YOLO
except ImportError:
    print("ERROR: ultralytics not installed. Run: pip install ultralytics")
    sys.exit(1)


def download_model():
    """Download YOLOv8n model to models directory."""
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    model_path = models_dir / "yolov8n.pt"
    
    if model_path.exists():
        print(f"Model already exists at {model_path}")
        return str(model_path)
    
    print("Downloading YOLOv8n model...")
    print("Source: https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt")
    print("License: AGPL-3.0")
    
    try:
        # YOLO automatically downloads the model if not found
        model = YOLO("yolov8n.pt")
        # Save to our models directory
        model.save(str(model_path))
        print(f"Model saved to {model_path}")
        return str(model_path)
    except Exception as e:
        print(f"ERROR: Failed to download model: {e}")
        sys.exit(1)


if __name__ == "__main__":
    download_model()
