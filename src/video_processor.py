"""
Video frame processor with frame skipping and annotation.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Generator, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger("fireguard")


@dataclass
class VideoInfo:
    """Video metadata."""
    width: int
    height: int
    fps: float
    frame_count: int
    duration: float


class VideoProcessor:
    """Process video frames with skipping and annotation."""
    
    def __init__(self, frame_stride: int = 3):
        """
        Initialize video processor.
        
        Args:
            frame_stride: Process every Nth frame
        """
        self.frame_stride = frame_stride
    
    def get_video_info(self, video_path: str) -> VideoInfo:
        """
        Get video metadata without loading frames.
        
        Args:
            video_path: Path to video file
            
        Returns:
            VideoInfo object
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        return VideoInfo(
            width=width,
            height=height,
            fps=fps,
            frame_count=frame_count,
            duration=duration
        )
    
    def frame_generator(self, video_path: str) -> Generator[Tuple[np.ndarray, int, float], None, None]:
        """
        Generate frames from video with stride.
        
        Args:
            video_path: Path to video file
            
        Yields:
            Tuple of (frame, frame_idx, timestamp)
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0  # Default assumption
        
        frame_idx = 0
        processed_idx = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Only yield every Nth frame
            if frame_idx % self.frame_stride == 0:
                timestamp = frame_idx / fps
                yield frame, processed_idx, timestamp
                processed_idx += 1
            
            frame_idx += 1
        
        cap.release()
        logger.info(f"Processed {processed_idx} frames from {frame_idx} total frames")
    
    def annotate_frame(self, frame: np.ndarray, detections: list, 
                       tracks: Optional[dict] = None) -> np.ndarray:
        """
        Draw bounding boxes and track info on frame.
        
        Args:
            frame: Input frame (BGR)
            detections: List of Detection objects
            tracks: Optional dict of track_id -> Track info
            
        Returns:
            Annotated frame
        """
        annotated = frame.copy()
        
        # Draw detections
        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det.bbox_xyxy]
            
            # Color based on class
            if det.cls_name == "fire":
                color = (0, 0, 255)  # Red
            elif det.cls_name == "smoke":
                color = (128, 128, 128)  # Gray
            else:
                color = (0, 255, 0)  # Green
            
            # Draw box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{det.cls_name} {det.conf:.2f}"
            cv2.putText(annotated, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # Draw track states if provided
        if tracks:
            for track_id, track in tracks.items():
                if track.get("state") == "VERIFIED":
                    # Draw verified indicator
                    x1, y1, x2, y2 = [int(v) for v in track.get("bbox", [0, 0, 0, 0])]
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 165, 255), 3)  # Orange thick
        
        return annotated
    
    def save_frame(self, frame: np.ndarray, output_path: str):
        """Save frame to file."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(output_path, frame)
