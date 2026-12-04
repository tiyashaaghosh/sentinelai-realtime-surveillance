# SentinelAI – Real-Time Intelligent Surveillance System

SentinelAI is a local, browser-based surveillance prototype built with Python, Flask and OpenCV. It streams a connected camera to a dashboard, detects motion, provides low-light image enhancement and records review prompts in an event log.

## Features

- Live webcam stream in a browser dashboard
- Motion detection using OpenCV background subtraction
- Configurable motion detection and review-alert controls
- Night-vision-style enhancement using CLAHE and brightness/contrast adjustment
- Timestamped activity log
- Local processing; camera frames are not uploaded to a cloud service

## Important scope note

The current version does **not** contain a trained theft-recognition model. It flags sustained or large motion as an event for human review. Motion is not proof of theft, and this prototype should not be used as the sole basis for security, disciplinary, or law-enforcement decisions. Night vision is software image enhancement, not true infrared night vision.

## Requirements

- Python 3.9+
- A webcam or camera accessible to OpenCV
- macOS, Windows or Linux

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Open **http://127.0.0.1:5000** in your browser and select **Start monitoring**.

## macOS camera permission

If the camera cannot be opened, allow camera access for the terminal or application running Python under **System Settings → Privacy & Security → Camera**, then restart the app.

## Project structure

```text
SentinelAI/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## How it works

1. Flask serves the dashboard and an MJPEG camera stream.
2. OpenCV reads frames from the selected local camera.
3. Background subtraction identifies moving regions.
4. A transparent heuristic flags unusually large or sustained motion for review.
5. Optional CLAHE-based processing enhances contrast in dim scenes.
6. Events are shown in the dashboard's activity log.

## Limitations and next steps

- Motion detection can be affected by lighting changes, shadows, camera movement and busy backgrounds.
- The current suspicious-activity heuristic is not a theft classifier.
- Night vision enhancement cannot recover details absent from the camera sensor.
- A future version could add a validated person/object detection model, configurable zones, secure authentication, encrypted remote access, and a properly evaluated event-classification model.

## Privacy

This prototype processes video locally by default and does not intentionally save or transmit camera footage. Use it only where you have permission to monitor, provide appropriate notice, and follow applicable privacy laws and institutional policies.

---
**Project:** SentinelAI – Real-Time Intelligent Surveillance System  
**Domain:** Computer Vision · Python · OpenCV · Flask
