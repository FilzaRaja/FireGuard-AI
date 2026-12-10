"""
Alert generator - creates bilingual (English + Urdu) alert text.
"""

from typing import Dict
from enum import Enum
import logging

logger = logging.getLogger("fireguard")


class Severity(Enum):
    """Alert severity levels."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class AlertGenerator:
    """Generate bilingual alert text for verified incidents."""
    
    def __init__(self):
        """Initialize alert generator."""
        pass
    
    def calculate_severity(self, cls_name: str, confidence: float, 
                          bbox_area: float, has_growth: bool = False) -> Severity:
        """
        Calculate severity from detection parameters.
        
        Heuristic (labeled as such in UI):
        - Fire > Smoke
        - Higher confidence > Lower confidence
        - Larger area > Smaller area
        - Growing bbox > Stable bbox
        
        Args:
            cls_name: Detection class (fire or smoke)
            confidence: Detection confidence
            bbox_area: Bounding box area in pixels
            has_growth: Whether bbox is growing over time
            
        Returns:
            Severity enum
        """
        score = 0
        
        # Class weight
        if cls_name == "fire":
            score += 2
        else:  # smoke
            score += 1
        
        # Confidence weight
        if confidence > 0.7:
            score += 2
        elif confidence > 0.5:
            score += 1
        
        # Area weight (normalized, assuming max area ~50000 pixels)
        area_normalized = min(bbox_area / 50000, 1.0)
        if area_normalized > 0.5:
            score += 2
        elif area_normalized > 0.2:
            score += 1
        
        # Growth weight
        if has_growth:
            score += 1
        
        # Map score to severity
        if score >= 5:
            return Severity.HIGH
        elif score >= 3:
            return Severity.MEDIUM
        else:
            return Severity.LOW
    
    def generate_alert(self, incident: Dict, camera: Dict) -> Dict:
        """
        Generate bilingual alert text.
        
        Args:
            incident: Incident dict with verification details
            camera: Camera dict with location info
            
        Returns:
            Dict with English and Urdu alert text
        """
        cls_name = incident.get("cls_name", "unknown")
        severity = incident.get("severity", "MEDIUM")
        camera_name = camera.get("name", "Unknown Camera")
        bearing = incident.get("bearing", 0)
        range_min = incident.get("range_min", 0)
        range_max = incident.get("range_max", 0)
        time_to_verify = incident.get("time_to_verify_s", 0)
        
        # English alert
        en_text = self._generate_english_alert(
            cls_name, severity, camera_name, bearing, range_min, range_max, time_to_verify
        )
        
        # Urdu alert (RTL)
        ur_text = self._generate_urdu_alert(
            cls_name, severity, camera_name, bearing, range_min, range_max, time_to_verify
        )
        
        return {
            "en": en_text,
            "ur": ur_text,
            "severity": severity,
            "simulated": True
        }
    
    def _generate_english_alert(self, cls_name: str, severity: str, camera_name: str,
                                bearing: float, range_min: float, range_max: float,
                                time_to_verify: float) -> str:
        """Generate English alert text."""
        severity_emoji = {
            "LOW": "⚠️",
            "MEDIUM": "🔥",
            "HIGH": "🚨"
        }.get(severity, "⚠️")
        
        distance_str = f"{int(range_min)}-{int(range_max)}m"
        
        alert = (
            f"{severity_emoji} {severity} SEVERITY\n"
            f"Fire/Smoke Detected at {camera_name}\n"
            f"Bearing: {bearing:.0f}° | Distance: {distance_str}\n"
            f"Verified in {time_to_verify:.1f}s\n"
            f"[SIMULATED DELIVERY]"
        )
        
        return alert
    
    def _generate_urdu_alert(self, cls_name: str, severity: str, camera_name: str,
                             bearing: float, range_min: float, range_max: float,
                             time_to_verify: float) -> str:
        """
        Generate Urdu alert text (RTL).
        
        Note: This uses basic Urdu text. For proper rendering,
        an Urdu Nastaliq font should be bundled locally.
        """
        severity_urdu = {
            "LOW": "کم شدت",
            "MEDIUM": "متوسط شدت",
            "HIGH": "زیادہ شدت"
        }.get(severity, "شدت")
        
        distance_str = f"{int(range_min)}-{int(range_max)} میٹر"
        
        # Urdu text (will be rendered RTL)
        alert_urdu = (
            f"آگ/دھواں کا پتہ چلا\n"
            f"کیمرہ: {camera_name}\n"
            f"سمت: {bearing:.0f} درجے | فاصلہ: {distance_str}\n"
            f"تصدیق میں {time_to_verify:.1f} سیکنڈ\n"
            f"شدت: {severity_urdu}\n"
            f"[محاکاتہ ڈیلیوری]"
        )
        
        return alert_urdu
