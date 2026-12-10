"""
Unit test for temporal verifier.
Tests that flicker does NOT verify and persistence DOES.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from detector import Detection
from temporal_verifier import TemporalVerifier, TrackState


def create_detection(cls_name: str, conf: float, bbox: list, frame_idx: int) -> Detection:
    """Create a synthetic detection for testing."""
    return Detection(
        cls=0 if cls_name == "fire" else 1,
        cls_name=cls_name,
        conf=conf,
        bbox_xyxy=bbox,
        frame_idx=frame_idx,
        timestamp=frame_idx / 30.0
    )


def test_flicker_does_not_verify():
    """Test that flickering detections do NOT verify."""
    print("Test 1: Flickering detections should NOT verify")
    
    verifier = TemporalVerifier(k=6, n=10)
    
    # Simulate flicker: detection appears in frames 0, 2, 4, 6, 8, 10 (alternating)
    # This should NOT reach 6 detections in any 10-frame window
    for i in range(15):
        if i % 2 == 0:
            detections = [create_detection("fire", 0.8, [100, 100, 200, 200], i)]
        else:
            detections = []
        
        result = verifier.process_frame(detections, i, 640, 480)
        
        # Check if any track verified
        verified = [t for t in result["tracks"].values() if t["state"] == "VERIFIED"]
        if verified:
            print(f"  ❌ FAILED: Track verified at frame {i} (should not verify)")
            return False
    
    print("  ✅ PASSED: No tracks verified (flicker suppressed)")
    return True


def test_persistence_does_verify():
    """Test that persistent detections DO verify."""
    print("Test 2: Persistent detections should verify")
    
    verifier = TemporalVerifier(k=6, n=10)
    
    # Simulate persistence: detection appears in 8 consecutive frames
    # This should verify after frame 7 (6th detection)
    for i in range(15):
        if i < 10:  # Detections for first 10 frames
            detections = [create_detection("fire", 0.8, [100, 100, 200, 200], i)]
        else:
            detections = []
        
        result = verifier.process_frame(detections, i, 640, 480)
        
        # Check if any track verified
        verified = [t for t in result["tracks"].values() if t["state"] == "VERIFIED"]
        if verified:
            print(f"  ✅ PASSED: Track verified at frame {i}")
            return True
    
    print("  ❌ FAILED: Track never verified (should have verified)")
    return False


def test_ignore_zone():
    """Test that detections in ignore zones never verify."""
    print("Test 3: Detections in ignore zones should NOT verify")
    
    # Define an ignore zone covering the center
    ignore_zones = [[[0.3, 0.3], [0.7, 0.3], [0.7, 0.7], [0.3, 0.7]]]
    verifier = TemporalVerifier(k=6, n=10, ignore_zones=ignore_zones)
    
    # Simulate persistent detection in ignore zone (center of frame)
    # Center of 640x480 is 320, 240 - normalized to 0.5, 0.5 which is inside the zone
    for i in range(15):
        detections = [create_detection("fire", 0.8, [300, 220, 340, 260], i)]  # Center
        
        result = verifier.process_frame(detections, i, 640, 480)
        
        # Check if any track verified
        verified = [t for t in result["tracks"].values() if t["state"] == "VERIFIED"]
        if verified:
            print(f"  ❌ FAILED: Track in ignore zone verified at frame {i}")
            return False
    
    print("  ✅ PASSED: No tracks verified (ignore zone working)")
    return True


def test_smoke_persistence():
    """Test that smoke requires area persistence."""
    print("Test 4: Smoke with flickering area should NOT verify")
    
    verifier = TemporalVerifier(k=6, n=10)
    
    # Simulate smoke with wildly varying bbox area (flickering)
    for i in range(15):
        if i < 10:
            # Alternate between very small and very large boxes
            if i % 2 == 0:
                bbox = [100, 100, 150, 150]  # Small (2500 pixels)
            else:
                bbox = [100, 100, 400, 400]  # Large (90000 pixels)
            detections = [create_detection("smoke", 0.8, bbox, i)]
        else:
            detections = []
        
        result = verifier.process_frame(detections, i, 640, 480)
        
        # Check if any track verified
        verified = [t for t in result["tracks"].values() if t["state"] == "VERIFIED"]
        if verified:
            print(f"  ❌ FAILED: Smoke with flickering area verified at frame {i}")
            return False
    
    print("  ✅ PASSED: Smoke with flickering area did not verify")
    return True


def main():
    """Run all unit tests."""
    print("="*50)
    print("Temporal Verifier Unit Tests")
    print("="*50)
    print()
    
    results = []
    results.append(test_flicker_does_not_verify())
    results.append(test_persistence_does_verify())
    results.append(test_ignore_zone())
    results.append(test_smoke_persistence())
    
    print()
    print("="*50)
    print(f"Results: {sum(results)}/{len(results)} tests passed")
    print("="*50)
    
    if all(results):
        print("✅ All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    exit(main())
