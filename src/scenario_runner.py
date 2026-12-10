"""
Scenario runner - processes demo clips and saves replay JSON.
Enables instant, deterministic demo playback.
"""

import json
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import logging

from detector import Detector
from video_processor import VideoProcessor
from temporal_verifier import TemporalVerifier
from geolocator import Geolocator
from incident_engine import IncidentEngine
from utils import load_config

logger = logging.getLogger("fireguard")


class ScenarioRunner:
    """
    Run a demo scenario through the full pipeline and save replay JSON.
    
    The replay contains:
    - Downsampled annotated frames (saved as images)
    - Track states per frame
    - Verified events
    - Incident data
    
    This enables instant, deterministic playback in the UI.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize scenario runner.
        
        Args:
            config: Configuration dict
        """
        self.config = config
        
        # Initialize components
        self.detector = Detector(
            model_path=config["model"]["path"],
            conf_fire=config["detector"]["conf_fire"],
            conf_smoke=config["detector"]["conf_smoke"],
            imgsz=config["model"]["imgsz"]
        )
        
        self.video_processor = VideoProcessor(
            frame_stride=config["video"]["frame_stride"]
        )
        
        self.verifier = TemporalVerifier(
            k=config["verifier"]["k"],
            n=config["verifier"]["n"],
            iou_match=config["verifier"]["iou_match"]
        )
        
        self.incident_engine = IncidentEngine(
            incidents_file=config["paths"]["incidents"]
        )
    
    def run_scenario(self, video_path: str, camera_id: str, 
                     output_dir: str = "replays") -> Dict:
        """
        Run a scenario and save replay data.
        
        Args:
            video_path: Path to video file
            camera_id: Camera ID from cameras.json
            output_dir: Directory to save replay data
            
        Returns:
            Replay data dict
        """
        logger.info(f"Running scenario: {video_path}")
        
        # Load camera config
        cameras = self._load_cameras()
        camera = next((c for c in cameras["cameras"] if c["id"] == camera_id), None)
        if not camera:
            raise ValueError(f"Camera {camera_id} not found")
        
        # Initialize geolocator
        geolocator = Geolocator(camera)
        
        # Setup ignore zones
        ignore_zones = camera.get("ignore_zones", [])
        if ignore_zones:
            ignore_zones = [zone["polygon"] for zone in ignore_zones]
        self.verifier.ignore_zones = ignore_zones
        
        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        scenario_name = Path(video_path).stem
        scenario_dir = output_path / scenario_name
        scenario_dir.mkdir(exist_ok=True)
        
        frames_dir = scenario_dir / "frames"
        frames_dir.mkdir(exist_ok=True)
        
        # Get video info
        video_info = self.video_processor.get_video_info(video_path)
        
        # Replay data structure
        replay = {
            "scenario_name": scenario_name,
            "video_path": video_path,
            "camera_id": camera_id,
            "camera": camera,
            "video_info": {
                "width": video_info.width,
                "height": video_info.height,
                "fps": video_info.fps,
                "frame_count": video_info.frame_count,
                "duration": video_info.duration
            },
            "config": {
                "frame_stride": self.config["video"]["frame_stride"],
                "verifier_k": self.config["verifier"]["k"],
                "verifier_n": self.config["verifier"]["n"]
            },
            "frames": [],
            "verified_events": [],
            "incidents": [],
            "created_at": datetime.now().isoformat()
        }
        
        # Reset verifier
        self.verifier.reset()
        
        # Process frames
        frame_idx = 0
        for frame, processed_idx, timestamp in self.video_processor.frame_generator(video_path):
            # Detect
            detections = self.detector.detect(frame, processed_idx, timestamp)
            
            # Verify
            verifier_result = self.verifier.process_frame(
                detections, processed_idx, video_info.width, video_info.height
            )
            
            # Check for new verified events
            for event in verifier_result["verified_events"]:
                # Add first_seen_idx
                track = self.verifier.tracks[event["track_id"]]
                event["first_seen_idx"] = track.first_seen_idx
                
                # Estimate location
                geolocation = geolocator.estimate_location(event["bbox"])
                event.update(geolocation)
                
                # Create incident
                incident = self.incident_engine.create_incident(
                    event, camera, geolocation
                )
                replay["incidents"].append({
                    "id": incident.id,
                    "cls_name": incident.cls_name,
                    "severity": incident.severity,
                    "time_to_verify_s": incident.time_to_verify_s,
                    "alert_en": incident.alert_en,
                    "alert_ur": incident.alert_ur
                })
                
                replay["verified_events"].append(event)
            
            # Annotate frame
            annotated = self.video_processor.annotate_frame(
                frame, detections, verifier_result["tracks"]
            )
            
            # Save annotated frame (downsampled)
            frame_path = frames_dir / f"frame_{processed_idx:04d}.jpg"
            self.video_processor.save_frame(annotated, str(frame_path))
            
            # Store frame data
            replay["frames"].append({
                "frame_idx": processed_idx,
                "timestamp": timestamp,
                "detections": [
                    {
                        "cls_name": d.cls_name,
                        "conf": d.conf,
                        "bbox": d.bbox_xyxy
                    } for d in detections
                ],
                "tracks": verifier_result["tracks"],
                "frame_path": str(frame_path.relative_to(scenario_dir))
            })
            
            frame_idx += 1
            if frame_idx % 10 == 0:
                logger.info(f"Processed {frame_idx} frames")
        
        # Save replay JSON
        replay_path = scenario_dir / "replay.json"
        with open(replay_path, "w") as f:
            json.dump(replay, f, indent=2)
        
        logger.info(f"Replay saved to {replay_path}")
        logger.info(f"Verified events: {len(replay['verified_events'])}")
        
        return replay
    
    def _load_cameras(self) -> Dict:
        """Load cameras configuration."""
        cameras_file = self.config.get("cameras_file", "data/cameras.json")
        with open(cameras_file, "r") as f:
            return json.load(f)
