"""
Incident engine - manages incident objects and persistence.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
import logging

from alert import AlertGenerator, Severity

logger = logging.getLogger("fireguard")


@dataclass
class Incident:
    """A verified fire/smoke incident."""
    id: str
    camera_id: str
    first_seen_ts: float
    verified_ts: float
    time_to_verify_s: float
    cls_name: str
    confidence: float
    severity: str
    bearing: float
    range_min: float
    range_max: float
    cone: List[List[float]]
    center: List[float]
    snapshot_path: Optional[str] = None
    status: str = "ACTIVE"
    alert_en: str = ""
    alert_ur: str = ""


class IncidentEngine:
    """Manage incidents and generate alerts."""
    
    def __init__(self, incidents_file: str = "data/incidents.json"):
        """
        Initialize incident engine.
        
        Args:
            incidents_file: Path to JSON file for persistence
        """
        self.incidents_file = Path(incidents_file)
        self.incidents_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.incidents: Dict[str, Incident] = {}
        self.alert_generator = AlertGenerator()
        
        # Load existing incidents
        self._load_incidents()
    
    def create_incident(self, verified_event: Dict, camera: Dict, 
                        geolocation: Dict, snapshot_path: Optional[str] = None) -> Incident:
        """
        Create a new incident from a verified event.
        
        Args:
            verified_event: Verified event from temporal_verifier
            camera: Camera configuration
            geolocation: Geolocation estimate
            snapshot_path: Optional path to snapshot image
            
        Returns:
            Incident object
        """
        # Generate unique ID
        incident_id = f"inc_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{verified_event['track_id']}"
        
        # Calculate time to verify
        first_seen_idx = verified_event.get("first_seen_idx", verified_event["verified_idx"])
        verified_idx = verified_event["verified_idx"]
        # Assume 30 FPS for time calculation (will be updated with real timestamps)
        time_to_verify = (verified_idx - first_seen_idx) / 30.0
        
        # Calculate severity
        bbox = verified_event.get("bbox", [0, 0, 0, 0])
        bbox_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
        confidence = verified_event.get("confidence", 0.5)
        cls_name = verified_event.get("cls_name", "unknown")
        
        severity = self.alert_generator.calculate_severity(
            cls_name, confidence, bbox_area
        ).value
        
        # Create incident
        incident = Incident(
            id=incident_id,
            camera_id=camera["id"],
            first_seen_ts=first_seen_idx / 30.0,
            verified_ts=verified_idx / 30.0,
            time_to_verify_s=time_to_verify,
            cls_name=cls_name,
            confidence=confidence,
            severity=severity,
            bearing=geolocation["bearing"],
            range_min=geolocation["range_min"],
            range_max=geolocation["range_max"],
            cone=geolocation["cone"],
            center=geolocation["center"],
            snapshot_path=snapshot_path,
            status="ACTIVE"
        )
        
        # Generate alert text
        alert_data = self.alert_generator.generate_alert(
            asdict(incident), camera
        )
        incident.alert_en = alert_data["en"]
        incident.alert_ur = alert_data["ur"]
        
        # Store incident
        self.incidents[incident_id] = incident
        self._save_incidents()
        
        logger.info(f"Created incident {incident_id}: {cls_name} {severity}")
        
        return incident
    
    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Get incident by ID."""
        return self.incidents.get(incident_id)
    
    def get_all_incidents(self) -> List[Incident]:
        """Get all incidents."""
        return list(self.incidents.values())
    
    def get_active_incidents(self) -> List[Incident]:
        """Get active incidents."""
        return [inc for inc in self.incidents.values() if inc.status == "ACTIVE"]
    
    def _load_incidents(self):
        """Load incidents from JSON file."""
        if not self.incidents_file.exists():
            return
        
        try:
            with open(self.incidents_file, "r") as f:
                data = json.load(f)
            
            for inc_data in data:
                incident = Incident(**inc_data)
                self.incidents[incident.id] = incident
            
            logger.info(f"Loaded {len(self.incidents)} incidents from file")
        except Exception as e:
            logger.error(f"Failed to load incidents: {e}")
    
    def _save_incidents(self):
        """Save incidents to JSON file."""
        try:
            incidents_list = [asdict(inc) for inc in self.incidents.values()]
            with open(self.incidents_file, "w") as f:
                json.dump(incidents_list, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save incidents: {e}")
    
    def clear_incidents(self):
        """Clear all incidents (for testing)."""
        self.incidents = {}
        self._save_incidents()
