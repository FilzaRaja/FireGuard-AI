# FireGuard-AI
AI-powered early wildfire detection prototype for forest monitoring in Pakistan

FireGuard AI explores how computer vision and automated alerting can support earlier wildfire detection in forest areas such as Margalla Hills, Galiyat and Murree.The project was developed as a collaborative pitch competition project, combining a proposed technical solution with a business and implementation strategy.

Project Overview
Wildfires can spread rapidly when detection and reporting are delayed. FireGuard AI proposes a camera-based monitoring system designed to identify potential fire and smoke incidents and help forest personnel respond more quickly.

The project focuses on four stages:
1. Detection: Identifying potential fire and smoke using a pre-trained YOLOv8n model.
2. Verification: Applying temporal verification to reduce false alarms.
3. Location Estimation: Estimating a probable fire area using camera positioning and orientation.
4. Alerting: Preparing bilingual English and Urdu alert notifications.

Proposed Features
- Computer vision-based fire and smoke detection.
- Multi-frame temporal verification.
- Probable-area geolocation estimation.
- English and Urdu alert generation.
- Dashboard-based monitoring.
- Demo scenarios for presentation and evaluation.

Technology Stack
As described in the project documentation:
- Python
- YOLOv8n
- OpenCV
- Streamlit
- NumPy and Pandas
- Folium
- PyYAML
  
Limitations and Scope
The project materials identify several limitations:
- Fog and dust can cause false detections.
- Sun glare and sunsets may trigger false positives.
- Night-time detection is limited.
- Geolocation estimates are approximate.
- Camera positioning and terrain assumptions affect location accuracy.

Certain elements of the demonstration, including camera GPS positions and alert delivery, are simulated rather than connected to operational infrastructure.


Project Materials

- Project pitch presentation: FireGuard_AI_Pitch.pptx
- Project documentation: README and technical documentation (to be expanded).

Project Status
This repository initially documents the project conceptand presentation. Technical source code and implementation documentation will be added with the software contributor's participation.

Note: This repository documents a demonstration-stage project, not a fully deployed wildfire monitoring system. The demonstration used sample fire and smoke media for presentation purposes. It was not a field-tested wildfire monitoring system and no formal model-performance evaluation was conducted.
