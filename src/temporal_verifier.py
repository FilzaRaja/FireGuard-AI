"""
Temporal verifier - suppresses false alarms through multi-frame tracking.
This is the key innovation: flicker does NOT verify, persistence DOES.
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger("fireguard")


class TrackState(Enum):
    """Track states for temporal verification."""
    IDLE = "IDLE"
    CANDIDATE = "CANDIDATE"
    VERIFIED = "VERIFIED"
    CLEARED = "CLEARED"


@dataclass
class Track:
    """A tracked object across frames."""
    track_id: int
    cls_name: str
    state: TrackState = TrackState.IDLE
    bbox: List[float] = field(default_factory=list)
    confidence: float = 0.0
    frame_idx: int = 0
    first_seen_idx: int = 0
    verified_idx: Optional[int] = None
    detection_history: List[bool] = field(default_factory=list)  # Last N frames with detection
    bbox_area_history: List[float] = field(default_factory=list)  # For smoke persistence check


class TemporalVerifier:
    """
    Track detections across frames to suppress false alarms.
    
    States: IDLE -> CANDIDATE -> VERIFIED -> CLEARED
    - CANDIDATE: First detection in a region
    - VERIFIED: At least K detections in last N frames
    - CLEARED: No detections for a while (not implemented in MVP)
    """
    
    def __init__(self, k: int = 6, n: int = 10, iou_match: float = 0.3,
                 ignore_zones: Optional[List[List[List[float]]]] = None):
        """
        Initialize temporal verifier.
        
        Args:
            k: Minimum detections in last N frames to verify
            n: Lookback window size
            iou_match: IoU threshold for matching detections to tracks
            ignore_zones: List of polygon zones (normalized coords) to ignore
        """
        self.k = k
        self.n = n
        self.iou_match = iou_match
        self.ignore_zones = ignore_zones or []
        
        self.tracks: Dict[int, Track] = {}
        self.next_track_id = 0
    
    def process_frame(self, detections: List, frame_idx: int, 
                      frame_width: int, frame_height: int) -> Dict:
        """
        Process detections for a single frame.
        
        Args:
            detections: List of Detection objects
            frame_idx: Current frame index
            frame_width: Frame width for ignore zone checking
            frame_height: Frame height for ignore zone checking
            
        Returns:
            Dict with tracks, states, and verified events
        """
        # Filter detections in ignore zones
        valid_detections = self._filter_ignore_zones(detections, frame_width, frame_height)
        
        # Match detections to existing tracks
        matched_track_ids = set()
        new_detections = []
        
        for det in valid_detections:
            best_track_id, best_iou = self._match_detection(det)
            
            if best_track_id is not None and best_iou >= self.iou_match:
                # Update existing track
                track = self.tracks[best_track_id]
                track.bbox = det.bbox_xyxy
                track.confidence = det.conf
                track.frame_idx = frame_idx
                track.detection_history.append(True)
                track.bbox_area_history.append(self._bbox_area(det.bbox_xyxy))
                
                # Keep history at size N
                if len(track.detection_history) > self.n:
                    track.detection_history.pop(0)
                    track.bbox_area_history.pop(0)
                
                matched_track_ids.add(best_track_id)
            else:
                # New detection
                new_detections.append(det)
        
        # Create new tracks for unmatched detections
        for det in new_detections:
            self.next_track_id += 1
            new_track = Track(
                track_id=self.next_track_id,
                cls_name=det.cls_name,
                state=TrackState.CANDIDATE,
                bbox=det.bbox_xyxy,
                confidence=det.conf,
                frame_idx=frame_idx,
                first_seen_idx=frame_idx,
                detection_history=[True],
                bbox_area_history=[self._bbox_area(det.bbox_xyxy)]
            )
            self.tracks[self.next_track_id] = new_track
            matched_track_ids.add(self.next_track_id)
        
        # Update states for all tracks
        verified_events = []
        
        for track_id, track in self.tracks.items():
            if track_id not in matched_track_ids:
                # No detection this frame
                track.detection_history.append(False)
                track.bbox_area_history.append(track.bbox_area_history[-1] if track.bbox_area_history else 0)
                
                if len(track.detection_history) > self.n:
                    track.detection_history.pop(0)
                    track.bbox_area_history.pop(0)
            
            # Check if should verify
            if track.state == TrackState.CANDIDATE:
                if self._should_verify(track):
                    track.state = TrackState.VERIFIED
                    track.verified_idx = frame_idx
                    verified_events.append({
                        "track_id": track_id,
                        "cls_name": track.cls_name,
                        "verified_idx": frame_idx,
                        "confidence": track.confidence,
                        "bbox": track.bbox
                    })
                    logger.info(f"Track {track_id} VERIFIED at frame {frame_idx}")
        
        return {
            "tracks": {tid: self._track_to_dict(t) for tid, t in self.tracks.items()},
            "verified_events": verified_events,
            "frame_idx": frame_idx
        }
    
    def _filter_ignore_zones(self, detections: List, frame_width: int, 
                             frame_height: int) -> List:
        """Filter out detections in ignore zones."""
        if not self.ignore_zones:
            return detections
        
        valid = []
        for det in detections:
            x1, y1, x2, y2 = det.bbox_xyxy
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
            
            # Normalize to [0, 1]
            norm_x = center_x / frame_width
            norm_y = center_y / frame_height
            
            # Check if in any ignore zone
            in_ignore_zone = False
            for zone in self.ignore_zones:
                if self._point_in_polygon(norm_x, norm_y, zone):
                    in_ignore_zone = True
                    break
            
            if not in_ignore_zone:
                valid.append(det)
        
        return valid
    
    def _point_in_polygon(self, x: float, y: float, polygon: List[List[float]]) -> bool:
        """Check if point is in polygon using ray casting."""
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def _match_detection(self, detection) -> Tuple[Optional[int], float]:
        """Match detection to existing track using IoU."""
        best_track_id = None
        best_iou = 0.0
        
        for track_id, track in self.tracks.items():
            if track.cls_name != detection.cls_name:
                continue
            
            iou = self._calculate_iou(detection.bbox_xyxy, track.bbox)
            if iou > best_iou:
                best_iou = iou
                best_track_id = track_id
        
        return best_track_id, best_iou
    
    def _calculate_iou(self, bbox1: List[float], bbox2: List[float]) -> float:
        """Calculate IoU between two bounding boxes."""
        x1 = max(bbox1[0], bbox2[0])
        y1 = max(bbox1[1], bbox2[1])
        x2 = min(bbox1[2], bbox2[2])
        y2 = min(bbox1[3], bbox2[3])
        
        intersection = max(0, x2 - x1) * max(0, y2 - y1)
        
        area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
        area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _bbox_area(self, bbox: List[float]) -> float:
        """Calculate bounding box area."""
        return (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
    
    def _should_verify(self, track: Track) -> bool:
        """
        Check if track should be verified.
        
        Rules:
        - At least K detections in last N frames
        - For smoke: bbox area must be persistent or growing (not flickering)
        """
        detections_in_window = sum(track.detection_history)
        
        if detections_in_window < self.k:
            return False
        
        # Extra check for smoke: area persistence
        if track.cls_name == "smoke" and len(track.bbox_area_history) >= 3:
            # Check if area is stable or growing (not flickering)
            areas = track.bbox_area_history
            # Allow some variation but reject extreme flickering
            min_area = min(areas)
            max_area = max(areas)
            if max_area > 0 and (min_area / max_area) < 0.3:
                # Too much variation - likely flickering
                return False
        
        return True
    
    def _track_to_dict(self, track: Track) -> dict:
        """Convert track to dict for JSON serialization."""
        return {
            "track_id": track.track_id,
            "cls_name": track.cls_name,
            "state": track.state.value,
            "bbox": track.bbox,
            "confidence": track.confidence,
            "frame_idx": track.frame_idx,
            "first_seen_idx": track.first_seen_idx,
            "verified_idx": track.verified_idx
        }
    
    def reset(self):
        """Reset all tracks."""
        self.tracks = {}
        self.next_track_id = 0
