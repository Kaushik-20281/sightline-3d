# Sightline 3D — Real-Time Spatial Vision Digital Twin & Dynamic Flow Optimizer

[![Localhost Dashboard](https://img.shields.io/badge/Local_3D_Twin-http%3A%2F%2Flocalhost%3A8010-00FF41?style=for-the-badge)](http://localhost:8010)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Runtime_Dependencies-Zero-00FF41?style=for-the-badge)
![Security](https://img.shields.io/badge/Security-PBKDF2_%2B_HMAC--SHA256-0A66C2?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-21262D?style=for-the-badge)

**Sightline 3D** is a zero-dependency spatial intelligence and crowd-safety platform that projects 2D camera detections onto calibrated 3D floor coordinates via $3 \times 3$ projective homography, tracks multi-agent trajectories with a 4D linear Kalman filter, forecasts zone congestion 30 seconds ahead, and computes dynamic congestion-aware Dijkstra evacuation routes in real time.

> **Live Localhost 3D Digital Twin:** Start the server below and open **[http://localhost:8010](http://localhost:8010)** (`http://127.0.0.1:8010`) in your browser.

---

## Quick Start

Requires **Python 3.11+** (zero third-party runtime packages) or **Docker**.

### 1. Launch the Interactive 3D WebGL Digital Twin (`localhost:8010`)
```bash
# Linux / macOS
PYTHONPATH=src python -m sightline --port 8010

# Windows PowerShell
$env:PYTHONPATH="src"; python -m sightline --port 8010
```

Once running, open **[http://localhost:8010](http://localhost:8010)** in your browser (using the ephemeral `operator-demo` or `commander-demo` password printed in your terminal) to access:
* **Live Three.js 3D Viewport:** Real-time tracked agents, color-coded zone alert rings (`NOMINAL`, `ELEVATED`, `CRITICAL`), and venue switching (`metro_concourse` / `stadium_exit`).
* **Crowd-Surge Simulator:** Toggle real-time south-east bottleneck surges and inspect clearance time gains.
* **Role-Verified Gate Control FSM:** Sign in as `safety_operator` or `venue_commander` to toggle `OPEN`, `RESTRICTED`, and `LOCKED` states with an immutable audit log.

### 2. Non-Root Docker Container
```bash
docker build -t sightline-3d .
docker run --rm -p 8010:8010 sightline-3d
```
Then open **[http://localhost:8010](http://localhost:8010)**.

### 3
