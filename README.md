# SmartVision AI – Automated Traffic Violation Detection, Evidence Generation, and Enforcement Intelligence System

SmartVision AI is an AI-powered traffic safety monitoring and enforcement platform built using FastAPI, React, Vite, YOLOv8, EasyOCR, SQLite, and Advanced Computer Vision.

---

## 📖 Project Overview

Municipal traffic cameras operate under challenging real-world constraints—poor weather, low lighting, motion blur, and video compression. Standard deep learning detection models fail on these noisy, degraded feeds, leading to high false-alarm rates or missed violations.

**SmartVision AI** solves this by implementing an integrated **Image Quality Preprocessing and Double-Pass Inference Pipeline**:
1. **Quality Diagnostics**: Every incoming frame is analyzed for resolution, motion blur, contrast, and brightness.
2. **Dynamic Enhancement**: Low-quality images undergo targeted preprocessing, including Lanczos 2.0x upscaling, LAB-space CLAHE contrast enhancement, bilateral denoising, and adaptive sharpening.
3. **Double-Pass Inference**: Detections run on both raw and enhanced versions, dynamically keeping the set with the highest validation metrics.
4. **Nested Crop Verification**: Motorcycle coordinates are cropped, upscaled by 2.0x, and re-processed at lower thresholds (`conf=0.15`) to capture small, nested rider details that global models miss.
5. **Tamper-Resistant Evidence Logging**: OCR reads the violating vehicle registration, assigns a unique ID, writes the metadata, and stores the base64 evidence image directly to a SQLite database.



## 🗂️ Project Structure

```text
traffic-violation-detector/
├── backend/
│   ├── main.py               # FastAPI server with quality diagnostics, double-pass YOLOv8, EasyOCR, SQLite
│   ├── requirements.txt      # Backend Python dependencies
│   ├── helmet_detection.pt   # Dedicated helmet/no-helmet classifier model weights
│   └── yolov8n.pt            # YOLOv8 nano model weights (primary vehicle/person detector)
├── frontend/
│   ├── src/                  # React dashboard components, graphs, and Tailwind configurations
│   ├── package.json          # Node dependencies and scripts
│   ├── vite.config.js        # Vite configuration
│   └── index.html            # Entry HTML
├── scratch/                  # Test suites and validation helpers
│   ├── test_improvements.py  # Unit tests for upscaling, helmet logic, and API root response keys
│   ├── test_response_keys.py # Live endpoint validation checker
│   └── run_validation.py     # Batch model validation script
├── README.md                 # This unified guide
└── yolov8n.pt                # Primary YOLOv8 model copy
```

---

## 🚀 Setup & Run Instructions

### 1. Backend Setup (Python 3.10+)

Navigate to the `backend` directory, create a virtual environment, and install dependencies:
```bash
# Navigate to the backend directory
cd backend

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
pip install httpx
```

Start the FastAPI development server:
```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```
* On first launch, the server will check for the SQLite database `evidence.db`. If missing, it will automatically initialize the schemas and seed 30 days of historical logs.
* **API Documentation**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

### 2. Frontend Setup (Node.js v18+)

Navigate to the `frontend` directory, install packages, and launch the dashboard:
```bash
# Navigate to the frontend directory
cd ../frontend

# Install dependencies
npm install

# Start development server
npm run dev
```
* Access the interactive dashboard at: [http://localhost:5173](http://localhost:5173)

---

## 🧪 Automated Testing & Verification

1. **Unit Test Verification**:
   Verify that image quality checks, upscaling coordinates mapping, and three-state helmet evaluations function correctly:
   ```bash
   python scratch/test_improvements.py
   ```
2. **Endpoint Keys Validation**:
   With the FastAPI server running on port 8000, run the keys validator script to confirm that the quality diagnostics keys are present in the response payload root:
   ```bash
   python scratch/test_response_keys.py
   ```
   *Expected console output:*
   ```text
   Keys present in root:
    - detected_objects: ['bus', 'person', 'person', 'person', 'person', 'stop sign'] (Exists: True)
    - helmet_detected: False (Exists: True)
    - no_helmet_detected: False (Exists: True)
    - helmet_status: uncertain (Exists: True)
    - helmet_confidence: 0.0 (Exists: True)
    - helmet_violation: False (Exists: True)
    - image_quality: high (Exists: True)
    - enhancement_applied: False (Exists: True)
    - original_resolution: [810, 1080] (Exists: True)
    - enhanced_resolution: [810, 1080] (Exists: True)
   ```
