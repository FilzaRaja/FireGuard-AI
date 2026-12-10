"""
Test detector with a synthetic image to verify model loads and runs.
"""

import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from detector import Detector
from utils import load_config


def test_detector():
    """Test detector on a synthetic image."""
    print("Testing detector with synthetic image...")
    
    config = load_config()
    
    # Initialize detector
    detector = Detector(
        model_path=config["model"]["path"],
        conf_fire=config["detector"]["conf_fire"],
        conf_smoke=config["detector"]["conf_smoke"],
        imgsz=config["model"]["imgsz"]
    )
    
    print(f"✅ Model loaded from {config['model']['path']}")
    
    # Create a synthetic image (640x640 RGB)
    synthetic_image = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
    
    # Run inference
    detections = detector.detect(synthetic_image, frame_idx=0, timestamp=0.0)
    
    print(f"✅ Inference completed")
    print(f"   Detections: {len(detections)}")
    
    for det in detections:
        print(f"   - {det.cls_name}: {det.conf:.2%} at {det.bbox_xyxy}")
    
    print("\n✅ Detector test passed!")
    return True


if __name__ == "__main__":
    try:
        test_detector()
    except Exception as e:
        print(f"❌ Detector test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
