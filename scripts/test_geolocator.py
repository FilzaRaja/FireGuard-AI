"""
Test geolocator with a fixed example.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from geolocator import Geolocator
from utils import load_config


def test_geolocator():
    """Test geolocator with a fixed camera and detection."""
    print("Testing geolocator...")
    
    config = load_config()
    
    # Load camera config
    import json
    with open(config["cameras_file"], "r") as f:
        cameras_data = json.load(f)
    
    camera = cameras_data["cameras"][0]
    print(f"Camera: {camera['name']}")
    print(f"  Location: {camera['lat']}, {camera['lon']}")
    print(f"  Heading: {camera['heading_deg']}°")
    print(f"  FOV: {camera['hfov_deg']}°")
    
    # Initialize geolocator
    geolocator = Geolocator(camera)
    
    # Test with a detection in the center of the frame
    # Assuming 1920x1080 image
    bbox = [800, 400, 1000, 600]  # Center region
    
    print(f"\nDetection bbox: {bbox}")
    
    # Estimate location
    location = geolocator.estimate_location(bbox)
    
    print(f"\n✅ Location estimate:")
    print(f"  Bearing: {location['bearing']:.1f}°")
    print(f"  Range: {location['range_min']:.0f}-{location['range_max']:.0f}m")
    print(f"  Center: [{location['center'][0]:.4f}, {location['center'][1]:.4f}]")
    print(f"  Cone points: {len(location['cone'])}")
    
    # Print cone polygon
    print(f"\n  Cone polygon (lat, lon):")
    for i, point in enumerate(location['cone']):
        print(f"    {i+1}. [{point[0]:.4f}, {point[1]:.4f}]")
    
    print("\n✅ Geolocator test passed!")
    return True


if __name__ == "__main__":
    try:
        test_geolocator()
    except Exception as e:
        print(f"❌ Geolocator test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
