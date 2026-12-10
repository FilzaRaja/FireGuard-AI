"""
FireGuard AI - Streamlit Dashboard
Main application with 2 tabs: Live Monitor, Evidence
"""

import streamlit as st
import json
from pathlib import Path
import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import load_config, setup_logging, ensure_dir

# Page config
st.set_page_config(
    page_title="FireGuard AI",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark theme with ember-orange accent (#E8601C)
st.markdown("""
<style>
    .stApp {
        background-color: #1a1a1a;
    }
    .stApp header {
        background-color: #1a1a1a;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #E8601C;
        margin-bottom: 0.5rem;
    }
    .tag {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-left: 8px;
    }
    .tag-model {
        background-color: #3498db;
        color: white;
    }
    .tag-demo {
        background-color: #E8601C;
        color: white;
    }
    .status-pill {
        padding: 8px 16px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 1.1rem;
        text-align: center;
    }
    .status-monitoring {
        background-color: #7f8c8d;
        color: white;
    }
    .status-candidate {
        background-color: #f39c12;
        color: white;
    }
    .status-verified {
        background-color: #E8601C;
        color: white;
    }
    .alert-card {
        background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
        border-left: 4px solid #E8601C;
        padding: 16px;
        border-radius: 8px;
        margin: 16px 0;
    }
    .alert-urdu {
        direction: rtl;
        text-align: right;
        font-family: 'Noto Nastaliq Urdu', serif;
        font-size: 1.1rem;
        color: #ecf0f1;
        margin-top: 12px;
        padding-top: 12px;
        border-top: 1px solid #7f8c8d;
    }
    .kpi-tile {
        background-color: #2c3e50;
        padding: 16px;
        border-radius: 8px;
        text-align: center;
    }
    .kpi-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: #E8601C;
    }
    .kpi-label {
        font-size: 0.9rem;
        color: #bdc3c7;
    }
    .timeline-strip {
        height: 40px;
        background-color: #2c3e50;
        border-radius: 4px;
        overflow: hidden;
        display: flex;
    }
    .timeline-segment {
        flex: 1;
        border-right: 1px solid #34495e;
    }
    .timeline-idle { background-color: #7f8c8d; }
    .timeline-candidate { background-color: #f39c12; }
    .timeline-verified { background-color: #E8601C; }
</style>
""", unsafe_allow_html=True)

# Initialize logging
logger = setup_logging()

# Load config
try:
    config = load_config()
except Exception as e:
    st.error(f"Failed to load config: {e}")
    st.stop()

# Ensure directories exist
ensure_dir(config["paths"]["logs"])
ensure_dir(config["paths"]["reports"])
ensure_dir("data")
ensure_dir("demo")
ensure_dir("replays")

# Main header with tags
col1, col2 = st.columns([3, 1])
with col1:
    st.markdown('<h1 class="main-header">🔥 FireGuard AI</h1>', unsafe_allow_html=True)
    st.markdown("**Low-Cost Early Wildfire Detection for Pakistan**")
with col2:
    st.markdown('''
    <div style="text-align: right; margin-top: 20px;">
        <span class="tag tag-model">PRE-TRAINED MODEL</span>
        <span class="tag tag-demo">DEMO / SIMULATED</span>
    </div>
    ''', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3 = st.tabs(["Live Monitor", "Upload Video", "Evidence"])

# ==================== TAB 1: Live Monitor ====================
with tab1:
    st.header("Live Monitor")
    
    # Scenario selector
    scenarios = config.get("demo", {}).get("scenarios", [])
    scenario_names = [s["name"] for s in scenarios]
    
    if not scenario_names:
        st.warning("No scenarios configured in config.yaml")
    else:
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            selected_scenario = st.selectbox("Select Scenario", scenario_names)
        with col2:
            play_button = st.button("▶ Play Scenario", type="primary", use_container_width=True)
        with col3:
            st.markdown("")  # Spacer
        
        # Get selected scenario details
        scenario_idx = scenario_names.index(selected_scenario)
        scenario = scenarios[scenario_idx]
        scenario_name = Path(scenario["video_path"]).stem
        replay_path = Path("replays") / scenario_name / "replay.json"
        
        if play_button:
            if not replay_path.exists():
                st.error(f"Replay not found for '{selected_scenario}'. Run: python scripts/precompute_demo.py")
            else:
                # Load replay
                with open(replay_path, "r") as f:
                    replay = json.load(f)
                
                st.session_state["current_replay"] = replay
                st.session_state["current_frame_idx"] = 0
                st.session_state["playing"] = True
        
        # Display replay if loaded
        if "current_replay" in st.session_state:
            replay = st.session_state["current_replay"]
            frames = replay.get("frames", [])
            verified_events = replay.get("verified_events", [])
            incidents = replay.get("incidents", [])
            
            if not frames:
                st.warning("No frames in replay")
            else:
                # Frame navigation
                current_idx = st.session_state.get("current_frame_idx", 0)
                total_frames = len(frames)
                
                # Auto-play controls
                col1, col2, col3, col4 = st.columns([1, 1, 2, 2])
                with col1:
                    if st.button("⏮ Prev"):
                        st.session_state["current_frame_idx"] = max(0, current_idx - 1)
                        st.rerun()
                with col2:
                    if st.button("Next ⏭"):
                        st.session_state["current_frame_idx"] = min(total_frames - 1, current_idx + 1)
                        st.rerun()
                with col3:
                    frame_slider = st.slider("Frame", 0, total_frames - 1, current_idx)
                    if frame_slider != current_idx:
                        st.session_state["current_frame_idx"] = frame_slider
                        st.rerun()
                with col4:
                    st.markdown(f"Frame {current_idx + 1} / {total_frames}")
                
                # Get current frame data
                frame_data = frames[current_idx]
                frame_path = Path("replays") / scenario_name / frame_data["frame_path"]
                
                # Main content: video + map
                col_left, col_right = st.columns([3, 2])
                
                with col_left:
                    # Display frame
                    if frame_path.exists():
                        st.image(str(frame_path), use_column_width=True)
                    else:
                        st.error(f"Frame image not found: {frame_path}")
                    
                    # Status pill
                    tracks = frame_data.get("tracks", {})
                    has_verified = any(t.get("state") == "VERIFIED" for t in tracks.values())
                    has_candidate = any(t.get("state") == "CANDIDATE" for t in tracks.values())
                    
                    if has_verified:
                        status_class = "status-verified"
                        status_text = "🔥 VERIFIED FIRE"
                    elif has_candidate:
                        status_class = "status-candidate"
                        status_text = "⚠️ CANDIDATE"
                    else:
                        status_class = "status-monitoring"
                        status_text = "👁️ Monitoring"
                    
                    st.markdown(f'<div class="status-pill {status_class}">{status_text}</div>', unsafe_allow_html=True)
                    
                    # Timeline strip
                    st.markdown("### Timeline")
                    timeline_html = '<div class="timeline-strip">'
                    for i, f in enumerate(frames):
                        f_tracks = f.get("tracks", {})
                        f_has_verified = any(t.get("state") == "VERIFIED" for t in f_tracks.values())
                        f_has_candidate = any(t.get("state") == "CANDIDATE" for t in f_tracks.values())
                        
                        if f_has_verified:
                            seg_class = "timeline-verified"
                        elif f_has_candidate:
                            seg_class = "timeline-candidate"
                        else:
                            seg_class = "timeline-idle"
                        
                        timeline_html += f'<div class="timeline-segment {seg_class}"></div>'
                    timeline_html += '</div>'
                    st.markdown(timeline_html, unsafe_allow_html=True)
                
                with col_right:
                    # Map panel (folium)
                    st.markdown("### Estimated Location")
                    st.markdown('<span class="tag tag-demo">ESTIMATED / SIMULATED</span>', unsafe_allow_html=True)
                    
                    camera = replay.get("camera", {})
                    if camera:
                        try:
                            import folium
                            from streamlit_folium import st_folium
                            
                            # Create map centered on camera
                            m = folium.Map(
                                location=[camera["lat"], camera["lon"]],
                                zoom_start=12,
                                tiles="CartoDB dark_matter"
                            )
                            
                            # Camera marker
                            folium.Marker(
                                [camera["lat"], camera["lon"]],
                                popup=f"Camera: {camera.get('name', 'Unknown')}",
                                icon=folium.Icon(color="blue", icon="video-camera")
                            ).add_to(m)
                            
                            # Draw cone for verified incidents
                            if has_verified and incidents:
                                for incident in incidents:
                                    cone = incident.get("cone", [])
                                    if cone:
                                        folium.Polygon(
                                            locations=cone,
                                            color="#E8601C",
                                            fill=True,
                                            fill_color="#E8601C",
                                            fill_opacity=0.3,
                                            popup=f"Estimated fire area"
                                        ).add_to(m)
                            
                            st_folium(m, width="100%", height=300)
                        except ImportError:
                            st.info("Map requires folium and streamlit-folium")
                    
                    # KPI tiles
                    st.markdown("### Metrics")
                    kpi1, kpi2 = st.columns(2)
                    
                    # Time to first detection
                    first_detection_frame = None
                    for i, f in enumerate(frames):
                        if f.get("detections"):
                            first_detection_frame = i
                            break
                    
                    time_to_detect = 0
                    if first_detection_frame is not None and current_idx >= first_detection_frame:
                        fps = replay["video_info"]["fps"]
                        frame_stride = replay["config"]["frame_stride"]
                        time_to_detect = (current_idx - first_detection_frame) * frame_stride / fps
                    
                    with kpi1:
                        st.markdown(f'''
                        <div class="kpi-tile">
                            <div class="kpi-value">{time_to_detect:.1f}s</div>
                            <div class="kpi-label">Time to Detect</div>
                        </div>
                        ''', unsafe_allow_html=True)
                    
                    # Time to verify
                    time_to_verify = 0
                    if incidents:
                        time_to_verify = incidents[0].get("time_to_verify_s", 0)
                    
                    with kpi2:
                        st.markdown(f'''
                        <div class="kpi-tile">
                            <div class="kpi-value">{time_to_verify:.1f}s</div>
                            <div class="kpi-label">Time to Verify</div>
                        </div>
                        ''', unsafe_allow_html=True)
                    
                    # Alert card (appears when verified)
                    if has_verified and incidents:
                        st.markdown("### Alert")
                        incident = incidents[0]
                        
                        alert_html = f'''
                        <div class="alert-card">
                            <div style="color: #E8601C; font-weight: bold; font-size: 1.2rem;">
                                {incident.get("severity", "MEDIUM")} SEVERITY
                            </div>
                            <div style="color: #ecf0f1; margin-top: 8px;">
                                {incident.get("alert_en", "")}
                            </div>
                            <div class="alert-urdu">
                                {incident.get("alert_ur", "")}
                            </div>
                            <div style="margin-top: 8px; font-size: 0.8rem; color: #95a5a6;">
                                <span class="tag tag-demo">SIMULATED DELIVERY</span>
                            </div>
                        </div>
                        '''
                        st.markdown(alert_html, unsafe_allow_html=True)
                    
                    # Confidence
                    if frame_data.get("detections"):
                        max_conf = max(d["conf"] for d in frame_data["detections"])
                        st.markdown(f'''
                        <div class="kpi-tile">
                            <div class="kpi-value">{max_conf:.2%}</div>
                            <div class="kpi-label">Max Confidence</div>
                        </div>
                        ''', unsafe_allow_html=True)

# ==================== TAB 2: Upload Video ====================
with tab2:
    st.header("Upload Video for Fire Detection")
    st.markdown("Upload a video to process it through the fire detection pipeline in real-time.")
    
    # Video upload
    uploaded_file = st.file_uploader("Upload video file", type=["mp4", "avi", "mov", "mkv"])
    
    if uploaded_file is not None:
        # Save uploaded video temporarily
        temp_dir = Path("temp_uploads")
        temp_dir.mkdir(exist_ok=True)
        video_path = temp_dir / uploaded_file.name
        
        with open(video_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        st.success(f"Video uploaded: {uploaded_file.name}")
        
        # Process button
        if st.button("Process Video", type="primary"):
            with st.spinner("Processing video... This may take a few minutes."):
                try:
                    # Import processing modules
                    from detector import Detector
                    from video_processor import VideoProcessor
                    from temporal_verifier import TemporalVerifier
                    from geolocator import Geolocator
                    from incident_engine import IncidentEngine
                    import json
                    
                    # Initialize components
                    detector = Detector(
                        model_path=config["model"]["path"],
                        conf_fire=config["detector"]["conf_fire"],
                        conf_smoke=config["detector"]["conf_smoke"],
                        imgsz=config["model"]["imgsz"]
                    )
                    
                    video_processor = VideoProcessor(
                        frame_stride=config["video"]["frame_stride"]
                    )
                    
                    verifier = TemporalVerifier(
                        k=config["verifier"]["k"],
                        n=config["verifier"]["n"],
                        iou_match=config["verifier"]["iou_match"]
                    )
                    
                    # Load camera
                    with open(config["cameras_file"], "r") as f:
                        cameras_data = json.load(f)
                    camera = cameras_data["cameras"][0]
                    
                    geolocator = Geolocator(camera)
                    incident_engine = IncidentEngine(config["paths"]["incidents"])
                    
                    # Process video
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    video_info = video_processor.get_video_info(str(video_path))
                    total_frames = video_info.frame_count
                    
                    frame_count = 0
                    verified_incidents = []
                    
                    for frame, processed_idx, timestamp in video_processor.frame_generator(str(video_path)):
                        # Detect
                        detections = detector.detect(frame, processed_idx, timestamp)
                        
                        # Verify
                        verifier_result = verifier.process_frame(
                            detections, processed_idx, video_info.width, video_info.height
                        )
                        
                        # Check for verified events
                        for event in verifier_result["verified_events"]:
                            track = verifier.tracks[event["track_id"]]
                            event["first_seen_idx"] = track.first_seen_idx
                            
                            # Estimate location
                            geolocation = geolocator.estimate_location(event["bbox"])
                            event.update(geolocation)
                            
                            # Create incident
                            incident = incident_engine.create_incident(
                                event, camera, geolocation
                            )
                            verified_incidents.append(incident)
                        
                        # Update progress
                        frame_count += 1
                        progress = min(frame_count / total_frames, 1.0)
                        progress_bar.progress(progress)
                        status_text.text(f"Processing frame {frame_count}/{total_frames}")
                    
                    progress_bar.progress(1.0)
                    status_text.text("Processing complete!")
                    
                    # Display results
                    st.markdown("---")
                    st.subheader("Detection Results")
                    
                    if verified_incidents:
                        st.success(f"🔥 **FIRE/SMOKE DETECTED!** {len(verified_incidents)} incident(s) verified.")
                        
                        for i, incident in enumerate(verified_incidents):
                            st.markdown(f"### Incident {i+1}")
                            
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Severity", incident.severity)
                            col2.metric("Confidence", f"{incident.confidence:.2%}")
                            col3.metric("Time to Verify", f"{incident.time_to_verify_s:.1f}s")
                            
                            # Location
                            st.markdown(f"**Estimated Location:**")
                            st.markdown(f"- Bearing: {incident.bearing:.1f}°")
                            st.markdown(f"- Range: {incident.range_min:.0f}-{incident.range_max:.0f}m")
                            st.markdown(f"- Center: [{incident.center[0]:.4f}, {incident.center[1]:.4f}]")
                            
                            # Alert card
                            alert_html = f'''
                            <div class="alert-card">
                                <div style="color: #E8601C; font-weight: bold; font-size: 1.2rem;">
                                    {incident.severity} SEVERITY
                                </div>
                                <div style="color: #ecf0f1; margin-top: 8px;">
                                    {incident.alert_en}
                                </div>
                                <div class="alert-urdu">
                                    {incident.alert_ur}
                                </div>
                            </div>
                            '''
                            st.markdown(alert_html, unsafe_allow_html=True)
                            
                            # Notification options
                            st.markdown("#### Send Notification")
                            st.markdown('<span class="tag tag-demo">SIMULATED NOTIFICATION</span>', unsafe_allow_html=True)
                            
                            notification_method = st.selectbox(
                                "Notification Method",
                                ["Email", "Webhook", "SMS (Demo)", "WhatsApp (Demo)"]
                            )
                            
                            if notification_method == "Email":
                                email = st.text_input("Email Address", "fire-department@example.com")
                                if st.button("Send Email Alert", key=f"email_{i}"):
                                    st.info(f"[SIMULATED] Email alert sent to {email}")
                                    st.info(f"Subject: FIRE ALERT - {camera['name']}")
                                    st.info(f"Body: {incident.alert_en}")
                            
                            elif notification_method == "Webhook":
                                webhook_url = st.text_input("Webhook URL", "https://your-server.com/fire-alert")
                                if st.button("Send Webhook", key=f"webhook_{i}"):
                                    st.info(f"[SIMULATED] Webhook POST to {webhook_url}")
                                    webhook_payload = {
                                        'incident_id': incident.id,
                                        'camera_id': incident.camera_id,
                                        'severity': incident.severity,
                                        'location': {
                                            'bearing': incident.bearing,
                                            'range_min': incident.range_min,
                                            'range_max': incident.range_max,
                                            'center': incident.center
                                        },
                                        'timestamp': incident.verified_ts
                                    }
                                    st.info(f"Payload: {json.dumps(webhook_payload, indent=2)}")
                            
                            elif notification_method in ["SMS (Demo)", "WhatsApp (Demo)"]:
                                phone = st.text_input("Phone Number", "+92XXXXXXXXXX")
                                if st.button(f"Send {notification_method}", key=f"sms_{i}"):
                                    st.info(f"[SIMULATED] {notification_method} sent to {phone}")
                                    st.info(f"Message: {incident.alert_en}")
                            
                            st.markdown("---")
                    
                    else:
                        st.info("✅ No fire or smoke detected in this video.")
                        st.markdown("The temporal verifier successfully filtered out false alarms.")
                    
                    # Cleanup
                    video_path.unlink()
                    
                except Exception as e:
                    st.error(f"Error processing video: {e}")
                    import traceback
                    traceback.print_exc()
    
    else:
        st.info("Please upload a video file to begin processing.")
        st.markdown("""
        **Supported formats:** MP4, AVI, MOV, MKV
        
        **Processing:**
        - Video will be processed frame-by-frame
        - Fire/smoke detection using YOLO model
        - Temporal verification to suppress false alarms
        - Location estimation if fire is verified
        - Alert generation and notification options
        """)

# ==================== TAB 3: Evidence ====================
with tab3:
    st.header("Evidence")
    
    # Load evaluation results
    eval_results_path = Path(config["paths"]["reports"]) / "eval_results.json"
    
    if not eval_results_path.exists():
        st.info("Run `python scripts/evaluate.py` to generate evaluation metrics")
        st.markdown("""
        **Features:**
        - Alert comparison: WITH vs WITHOUT temporal verification
        - Event-level precision/recall/F1
        - False alerts per clip
        - Time to verify metrics
        - Known limitations list
        """)
    else:
        with open(eval_results_path, "r") as f:
            eval_results = json.load(f)
        
        # Model info
        col1, col2, col3 = st.columns(3)
        col1.metric("Test Set Size", f"{eval_results.get('test_set_size', 0)} clips")
        col2.metric("Model", eval_results.get('model', 'Unknown'))
        col3.markdown('<span class="tag tag-model">PRE-TRAINED</span>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Metrics
        metrics = eval_results.get("metrics", {})
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Precision", f"{metrics.get('precision', 0):.2%}")
        col2.metric("Recall", f"{metrics.get('recall', 0):.2%}")
        col3.metric("F1 Score", f"{metrics.get('f1_score', 0):.2%}")
        
        st.markdown("---")
        
        # Comparison
        comparison = eval_results.get("comparison", {})
        col1, col2 = st.columns(2)
        col1.metric("Alerts WITH Verifier", comparison.get("with_verifier", {}).get("alerts", 0))
        col2.metric("Alerts WITHOUT Verifier", comparison.get("without_verifier", {}).get("alerts", 0))
        
        st.markdown("---")
        
        # Chart
        chart_path = Path(config["paths"]["reports"]) / "evaluation_chart.png"
        if chart_path.exists():
            st.image(str(chart_path), use_column_width=True)
        
        # Known limitations
        st.markdown("### Known Limitations")
        limitations = [
            "Fog and dust can cause false detections",
            "Sunsets and sun glare may trigger false positives",
            "Limited effectiveness in low light / night conditions",
            "Brick kiln smoke requires ignore zones to suppress",
            "Cannot detect if camera lens is dirty or obstructed",
            "Geolocation estimates are approximate, not precise",
            "Assumes relatively flat terrain; mountains introduce error"
        ]
        
        for limit in limitations:
            st.markdown(f"- {limit}")

# Sidebar
st.sidebar.header("Settings")
st.sidebar.markdown("**Model:** PRE-TRAINED YOLOv8n")
st.sidebar.markdown("**License:** AGPL-3.0")
st.sidebar.markdown("[Model Info](models/README.md)")

st.sidebar.header("Status")
model_exists = Path("models/yolov8n.pt").exists()
if model_exists:
    st.sidebar.success("✅ Model loaded")
else:
    st.sidebar.warning("⚠️ Model missing")
    st.sidebar.markdown("Run: `python scripts/download_model.py`")

replay_count = len(list(Path("replays").glob("*/replay.json"))) if Path("replays").exists() else 0
if replay_count > 0:
    st.sidebar.success(f"✅ {replay_count} replays ready")
else:
    st.sidebar.warning("⚠️ No replays")
    st.sidebar.markdown("Run: `python scripts/precompute_demo.py`")

st.sidebar.header("Honesty Note")
st.sidebar.markdown("""
All simulated elements are labeled:
- Camera GPS: **SIMULATED**
- Alert delivery: **DEMO**
- Location: **ESTIMATED**
""")
