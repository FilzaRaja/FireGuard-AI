"""
Pre-compute demo replays for all scenarios.
Run this once to generate replay JSON files for instant demo playback.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import load_config, setup_logging
from scenario_runner import ScenarioRunner

logger = setup_logging()


def precompute_all_scenarios():
    """Pre-compute replays for all demo scenarios."""
    config = load_config()
    
    runner = ScenarioRunner(config)
    
    scenarios = config.get("demo", {}).get("scenarios", [])
    
    for scenario in scenarios:
        video_path = scenario["video_path"]
        camera_id = scenario["camera_id"]
        name = scenario["name"]
        
        if not Path(video_path).exists():
            logger.warning(f"Video not found: {video_path} - skipping")
            continue
        
        logger.info(f"Pre-computing: {name}")
        
        try:
            replay = runner.run_scenario(video_path, camera_id)
            logger.info(f"Completed: {name}")
        except Exception as e:
            logger.error(f"Failed: {name} - {e}")
    
    logger.info("Pre-computation complete")


if __name__ == "__main__":
    precompute_all_scenarios()
