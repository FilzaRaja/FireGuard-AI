"""
Geolocation estimator - projects probable fire area on a map.
Uses camera parameters to estimate bearing and range from detection bbox.
"""

import numpy as np
from typing import Dict, List, Tuple
import math
import logging

logger = logging.getLogger("fireguard")


class Geolocator:
    """
    Estimate fire location from camera parameters and detection bbox.
    
    Method:
    - Bearing: camera heading + horizontal offset of detection center
    - Range: ground-plane estimate from vertical position, with uncertainty band
    - Output: cone polygon representing probable area
    
    Assumptions:
    - Flat terrain (approximation)
    - Camera height and tilt are known
    - Detection bottom-center corresponds to ground contact point
    - Range estimates have ±30% uncertainty
    """
    
    def __init__(self, camera: Dict):
        """
        Initialize geolocator with camera parameters.
        
        Args:
            camera: Dict with lat, lon, heading_deg, hfov_deg, height_m, 
                   tilt_deg, image_width, image_height
        """
        self.camera = camera
    
    def estimate_location(self, bbox: List[float]) -> Dict:
        """
        Estimate location from detection bounding box.
        
        Args:
            bbox: [x1, y1, x2, y2] in pixel coordinates
            
        Returns:
            Dict with bearing, range_min, range_max, cone polygon, center point
        """
        # Calculate bearing
        bearing = self._calculate_bearing(bbox)
        
        # Calculate range band
        range_min, range_max = self._calculate_range(bbox)
        
        # Calculate cone polygon
        cone = self._calculate_cone(bearing, range_min, range_max)
        
        # Calculate center point
        center = self._calculate_center(bearing, range_min, range_max)
        
        return {
            "bearing": bearing,
            "range_min": range_min,
            "range_max": range_max,
            "cone": cone,
            "center": center,
            "estimated": True
        }
    
    def _calculate_bearing(self, bbox: List[float]) -> float:
        """
        Calculate bearing from camera heading and detection horizontal position.
        
        bearing = heading + (x_center / width - 0.5) * hfov
        """
        x1, y1, x2, y2 = bbox
        x_center = (x1 + x2) / 2
        width = self.camera["image_width"]
        hfov = self.camera["hfov_deg"]
        heading = self.camera["heading_deg"]
        
        # Horizontal offset from center (-0.5 to 0.5)
        offset = (x_center / width) - 0.5
        
        # Bearing in degrees
        bearing = heading + offset * hfov
        
        # Normalize to 0-360
        bearing = bearing % 360
        
        return bearing
    
    def _calculate_range(self, bbox: List[float]) -> Tuple[float, float]:
        """
        Calculate range band from detection vertical position.
        
        Uses ground-plane approximation:
        - Lower in frame = closer
        - Higher in frame = farther
        
        Falls back to default band if estimate is unreliable.
        """
        x1, y1, x2, y2 = bbox
        y_bottom = y2  # Bottom of bbox (ground contact)
        height = self.camera["image_height"]
        cam_height = self.camera["height_m"]
        tilt = self.camera["tilt_deg"]
        
        # Vertical angle from camera center
        # y_bottom / height gives position (0 at top, 1 at bottom)
        # Convert to angle from camera center
        vfov = self.camera.get("vfov_deg", 45)  # Assume 45 if not provided
        vertical_angle = tilt - ((y_bottom / height) - 0.5) * vfov
        
        # Ground-plane range estimate
        # range = cam_height / tan(vertical_angle)
        # This is a simplified model
        
        try:
            if abs(vertical_angle) < 5:  # Too close to horizontal
                # Use default range
                range_est = 900  # meters
            else:
                range_est = cam_height / math.tan(math.radians(vertical_angle))
            
            # Clamp to reasonable values
            range_est = max(100, min(5000, range_est))
            
            # Add ±30% uncertainty band
            range_min = range_est * 0.7
            range_max = range_est * 1.3
            
        except (ZeroDivisionError, ValueError):
            # Fallback to default
            range_min = 300
            range_max = 1500
        
        return range_min, range_max
    
    def _calculate_cone(self, bearing: float, range_min: float, 
                        range_max: float) -> List[List[float]]:
        """
        Calculate cone polygon in lat/lon coordinates.
        
        Creates a wedge shape from range_min to range_max at the bearing.
        """
        lat = self.camera["lat"]
        lon = self.camera["lon"]
        
        # Cone width (degrees of bearing spread)
        cone_width = 10  # degrees
        
        # Calculate 4 points of the cone
        bearings = [
            bearing - cone_width / 2,
            bearing + cone_width / 2,
            bearing + cone_width / 2,
            bearing - cone_width / 2
        ]
        ranges = [range_min, range_min, range_max, range_max]
        
        cone_points = []
        for b, r in zip(bearings, ranges):
            point = self._offset_from_bearing_range(lat, lon, b, r)
            cone_points.append(point)
        
        return cone_points
    
    def _calculate_center(self, bearing: float, range_min: float, 
                          range_max: float) -> List[float]:
        """Calculate center point of the cone."""
        lat = self.camera["lat"]
        lon = self.camera["lon"]
        range_center = (range_min + range_max) / 2
        
        return self._offset_from_bearing_range(lat, lon, bearing, range_center)
    
    def _offset_from_bearing_range(self, lat: float, lon: float, 
                                    bearing: float, range_m: float) -> List[float]:
        """
        Calculate lat/lon offset from a point given bearing and range.
        
        Uses Haversine approximation for small distances.
        """
        # Earth radius in meters
        R = 6371000
        
        # Convert bearing to radians
        bearing_rad = math.radians(bearing)
        
        # Angular distance
        angular_dist = range_m / R
        
        # Calculate new lat/lon
        lat_rad = math.radians(lat)
        lon_rad = math.radians(lon)
        
        new_lat_rad = math.asin(
            math.sin(lat_rad) * math.cos(angular_dist) +
            math.cos(lat_rad) * math.sin(angular_dist) * math.cos(bearing_rad)
        )
        
        new_lon_rad = lon_rad + math.atan2(
            math.sin(bearing_rad) * math.sin(angular_dist) * math.cos(lat_rad),
            math.cos(angular_dist) - math.sin(lat_rad) * math.sin(new_lat_rad)
        )
        
        new_lat = math.degrees(new_lat_rad)
        new_lon = math.degrees(new_lon_rad)
        
        return [new_lat, new_lon]
