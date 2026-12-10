"""
Evaluation script - computes metrics on test clips.
Reports event-level precision/recall, false alerts, time-to-verify.
"""

import json
import csv
from pathlib import Path
from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import load_config, setup_logging

logger = setup_logging()


def load_ground_truth(labels_file: str) -> Dict:
    """Load ground truth labels from CSV."""
    gt = {}
    with open(labels_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            clip_name = row["clip_name"]
            has_fire = row["has_fire"].lower() == "true"
            gt[clip_name] = has_fire
    return gt


def evaluate_replays(replay_dir: str, ground_truth: Dict) -> Dict:
    """
    Evaluate replay results against ground truth.
    
    Args:
        replay_dir: Directory containing replay JSON files
        ground_truth: Dict of clip_name -> has_fire
        
    Returns:
        Evaluation metrics dict
    """
    replay_path = Path(replay_dir)
    
    results = {
        "clips_evaluated": 0,
        "true_positives": 0,
        "false_positives": 0,
        "true_negatives": 0,
        "false_negatives": 0,
        "time_to_verify_seconds": [],
        "clips_with_verification": []
    }
    
    for scenario_dir in replay_path.iterdir():
        if not scenario_dir.is_dir():
            continue
        
        replay_file = scenario_dir / "replay.json"
        if not replay_file.exists():
            continue
        
        with open(replay_file, "r") as f:
            replay = json.load(f)
        
        clip_name = replay["scenario_name"]
        has_fire = ground_truth.get(clip_name, False)
        
        results["clips_evaluated"] += 1
        
        # Check if verification occurred
        verified_events = replay.get("verified_events", [])
        has_alert = len(verified_events) > 0
        
        if has_alert:
            results["clips_with_verification"].append(clip_name)
            # Calculate time to verify
            for event in verified_events:
                if "first_seen_idx" in event and "verified_idx" in event:
                    fps = replay["video_info"]["fps"]
                    frame_stride = replay["config"]["frame_stride"]
                    time_to_verify = (event["verified_idx"] - event["first_seen_idx"]) * frame_stride / fps
                    results["time_to_verify_seconds"].append(time_to_verify)
        
        # Confusion matrix
        if has_fire and has_alert:
            results["true_positives"] += 1
        elif not has_fire and has_alert:
            results["false_positives"] += 1
        elif not has_fire and not has_alert:
            results["true_negatives"] += 1
        elif has_fire and not has_alert:
            results["false_negatives"] += 1
    
    # Calculate metrics
    tp = results["true_positives"]
    fp = results["false_positives"]
    tn = results["true_negatives"]
    fn = results["false_negatives"]
    
    results["precision"] = tp / (tp + fp) if (tp + fp) > 0 else 0
    results["recall"] = tp / (tp + fn) if (tp + fn) > 0 else 0
    results["f1_score"] = 2 * (results["precision"] * results["recall"]) / (results["precision"] + results["recall"]) if (results["precision"] + results["recall"]) > 0 else 0
    
    results["false_alerts_per_clip"] = fp / results["clips_evaluated"] if results["clips_evaluated"] > 0 else 0
    
    if results["time_to_verify_seconds"]:
        results["median_time_to_verify"] = np.median(results["time_to_verify_seconds"])
        results["mean_time_to_verify"] = np.mean(results["time_to_verify_seconds"])
    else:
        results["median_time_to_verify"] = 0
        results["mean_time_to_verify"] = 0
    
    return results


def compare_with_without_verifier(replay_dir: str, ground_truth: Dict) -> Dict:
    """
    Compare alerts WITH vs WITHOUT temporal verification.
    
    This simulates what would happen if every detection triggered an alert.
    """
    replay_path = Path(replay_dir)
    
    results = {
        "with_verifier": {"alerts": 0, "clips": []},
        "without_verifier": {"alerts": 0, "clips": []}
    }
    
    for scenario_dir in replay_path.iterdir():
        if not scenario_dir.is_dir():
            continue
        
        replay_file = scenario_dir / "replay.json"
        if not replay_file.exists():
            continue
        
        with open(replay_file, "r") as f:
            replay = json.load(f)
        
        clip_name = replay["scenario_name"]
        
        # WITH verifier: count verified events
        verified_count = len(replay.get("verified_events", []))
        results["with_verifier"]["alerts"] += verified_count
        if verified_count > 0:
            results["with_verifier"]["clips"].append(clip_name)
        
        # WITHOUT verifier: count all frames with any detection
        frames_with_detections = 0
        for frame_data in replay.get("frames", []):
            if len(frame_data.get("detections", [])) > 0:
                frames_with_detections += 1
        
        # If any frame has detection, count as alert
        if frames_with_detections > 0:
            results["without_verifier"]["alerts"] += 1
            results["without_verifier"]["clips"].append(clip_name)
    
    return results


def save_results(results: Dict, comparison: Dict, output_dir: str):
    """Save evaluation results to JSON and generate chart."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save JSON
    results_file = output_path / "eval_results.json"
    full_results = {
        "test_set_size": results["clips_evaluated"],
        "model": "YOLOv8n (PRE-TRAINED)",
        "model_source": "Ultralytics",
        "metrics": results,
        "comparison": comparison,
        "evaluated_at": datetime.now().isoformat()
    }
    
    with open(results_file, "w") as f:
        json.dump(full_results, f, indent=2)
    
    logger.info(f"Results saved to {results_file}")
    
    # Generate bar chart
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Chart 1: Alerts with vs without verifier
    categories = ["With Verifier", "Without Verifier"]
    alert_counts = [
        comparison["with_verifier"]["alerts"],
        comparison["without_verifier"]["alerts"]
    ]
    
    ax1.bar(categories, alert_counts, color=["#2ecc71", "#e74c3c"])
    ax1.set_ylabel("Number of Alerts")
    ax1.set_title("Alerts: With vs Without Temporal Verification")
    ax1.set_ylim(0, max(alert_counts) * 1.2 if alert_counts else 1)
    
    # Chart 2: Precision/Recall
    metrics = ["Precision", "Recall", "F1 Score"]
    values = [results["precision"], results["recall"], results["f1_score"]]
    
    ax2.bar(metrics, values, color=["#3498db", "#9b59b6", "#f39c12"])
    ax2.set_ylabel("Score")
    ax2.set_title("Event-Level Metrics")
    ax2.set_ylim(0, 1.0)
    
    # Save chart
    chart_file = output_path / "evaluation_chart.png"
    plt.tight_layout()
    plt.savefig(chart_file, dpi=150, facecolor="#1e1e1e")
    plt.close()
    
    logger.info(f"Chart saved to {chart_file}")
    
    # Generate summary markdown
    summary_file = output_path / "results_summary.md"
    with open(summary_file, "w") as f:
        f.write("# FireGuard AI Evaluation Results\n\n")
        f.write(f"**Test Set Size:** {results['clips_evaluated']} clips\n")
        f.write(f"**Model:** YOLOv8n (PRE-TRAINED, not trained by FireGuard AI)\n")
        f.write(f"**Source:** Ultralytics\n\n")
        f.write("## Event-Level Metrics (WITH Temporal Verification)\n\n")
        f.write(f"- **Precision:** {results['precision']:.2%}\n")
        f.write(f"- **Recall:** {results['recall']:.2%}\n")
        f.write(f"- **F1 Score:** {results['f1_score']:.2%}\n")
        f.write(f"- **False Alerts per Clip:** {results['false_alerts_per_clip']:.2f}\n\n")
        f.write("## Verification Time\n\n")
        f.write(f"- **Median Time to Verify:** {results['median_time_to_verify']:.2f}s\n")
        f.write(f"- **Mean Time to Verify:** {results['mean_time_to_verify']:.2f}s\n\n")
        f.write("## Comparison: WITH vs WITHOUT Temporal Verification\n\n")
        f.write(f"- **Alerts WITH Verifier:** {comparison['with_verifier']['alerts']}\n")
        f.write(f"- **Alerts WITHOUT Verifier:** {comparison['without_verifier']['alerts']}\n")
        f.write(f"- **Reduction:** {comparison['without_verifier']['alerts'] - comparison['with_verifier']['alerts']} fewer alerts\n\n")
        f.write("## Clips with Verification\n\n")
        for clip in results["clips_with_verification"]:
            f.write(f"- {clip}\n")
    
    logger.info(f"Summary saved to {summary_file}")


def main():
    """Run evaluation on all demo clips."""
    config = load_config()
    
    # Load ground truth (create placeholder if not exists)
    labels_file = Path("demo/labels.csv")
    if labels_file.exists():
        ground_truth = load_ground_truth(str(labels_file))
    else:
        logger.warning("No labels.csv found - using placeholder ground truth")
        # Placeholder: assume all clips with "wildfire" or "flames" in name have fire
        ground_truth = {}
        for scenario in config.get("demo", {}).get("scenarios", []):
            video_path = scenario["video_path"]
            clip_name = Path(video_path).stem
            has_fire = "wildfire" in clip_name.lower() or "flames" in clip_name.lower()
            ground_truth[clip_name] = has_fire
    
    # Evaluate replays
    results = evaluate_replays("replays", ground_truth)
    
    # Compare with/without verifier
    comparison = compare_with_without_verifier("replays", ground_truth)
    
    # Save results
    save_results(results, comparison, config["paths"]["reports"])
    
    # Print summary
    print("\n" + "="*50)
    print("EVALUATION SUMMARY")
    print("="*50)
    print(f"Test Set Size: {results['clips_evaluated']} clips")
    print(f"Precision: {results['precision']:.2%}")
    print(f"Recall: {results['recall']:.2%}")
    print(f"F1 Score: {results['f1_score']:.2%}")
    print(f"False Alerts per Clip: {results['false_alerts_per_clip']:.2f}")
    print(f"Median Time to Verify: {results['median_time_to_verify']:.2f}s")
    print(f"\nAlerts WITH Verifier: {comparison['with_verifier']['alerts']}")
    print(f"Alerts WITHOUT Verifier: {comparison['without_verifier']['alerts']}")
    print("="*50)


if __name__ == "__main__":
    main()
