"""
Fire and smoke detector using YOLO.
"""

from pathlib import Path
from typing import List, Optional
import numpy as np
from dataclasses import dataclass
from datetime import datetime

try:
    from ultralytics import YOLO
except ImportError:
    raise ImportError("ultralytics not installed. Run: pip install ultralytics")


@dataclass
class Detection:
    """A single detection from the model."""
    cls: int  # Class index
    cls_name: str  # Class name (fire, smoke)
    conf: float  # Confidence score
    bbox_xyxy: List[float]  # [x1, y1, x2, y2]
    frame_idx: int  # Frame index in video
    timestamp: float  # Timestamp in seconds


class Detector:
    """YOLO-based fire and smoke detector."""
    
    # Class names mapping (YOLOv8 may have different indices)
    CLASS_NAMES = {
        0: "fire",
        1: "smoke"
    }
    
    def __init__(self, model_path: str, conf_fire: float = 0.35, 
                 conf_smoke: float = 0.40, imgsz: int = 640):
        """
        Initialize detector.
        
        Args:
            model_path: Path to YOLO model weights
            conf_fire: Confidence threshold for fire class
            conf_smoke: Confidence threshold for smoke class
            imgsz: Input image size
        """
        self.model_path = Path(model_path)
        self.conf_fire = conf_fire
        self.conf_smoke = conf_smoke
        self.imgsz = imgsz
        
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model not found at {model_path}. "
                "Run: python scripts/download_model.py"
            )
        
        self.model = YOLO(str(self.model_path))
        self.class_names = self.model.names
    
    def detect(self, frame: np.ndarray, frame_idx: int = 0, 
               timestamp: float = 0.0) -> List[Detection]:
        """
        Run inference on a single frame.
        
        Args:
            frame: Input image (BGR numpy array)
            frame_idx: Frame index in video
            timestamp: Timestamp in seconds
            
        Returns:
            List of Detection objects
        """
        results = self.model(frame, imgsz=self.imgsz, verbose=False)
        
        detections = []
        
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            
            for box in boxes:
                cls_idx = int(box.cls[0])
                conf = float(box.conf[0])
                bbox = box.xyxy[0].cpu().numpy().tolist()
                
                # Get class name
                cls_name = self.class_names.get(cls_idx, f"class_{cls_idx}")
                
                # Apply class-specific confidence threshold
                threshold = self._get_threshold(cls_name)
                if conf < threshold:
                    continue
                
                # Only keep fire and smoke detections
                if cls_name not in ["fire", "smoke"]:
                    continue
                
                detections.append(Detection(
                    cls=cls_idx,
                    cls_name=cls_name,
                    conf=conf,
                    bbox_xyxy=bbox,
                    frame_idx=frame_idx,
                    timestamp=timestamp
                ))
        
        return detections
    
    def _get_threshold(self, cls_name: str) -> float:
        """Get confidence threshold for a class."""
        if cls_name == "fire":
            return self.conf_fire
        elif cls_name == "smoke":
            return self.conf_smoke
        else:
            return 0.5  # Default threshold
