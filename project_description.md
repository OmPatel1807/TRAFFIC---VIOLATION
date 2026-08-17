# SmartVision AI: Automated Traffic Enforcement & Preprocessing Pipeline

SmartVision AI is an intelligent computer vision solution designed to solve one of the most persistent issues in traffic enforcement: **degraded, low-quality video/image inputs from urban CCTV networks.** 

By correcting frame quality before running AI models, the platform maximizes detection accuracy, minimizes false alarms, and automates evidence generation.

---

## 🚦 The Problem
Traffic safety monitoring (detecting helmet violations, signal jumps, triple riding, and wrong-side driving) heavily relies on camera networks. However, these feeds are routinely corrupted by:
* **Motion Blur** from fast-moving vehicles
* **Low Resolution** of cameras or distant targets
* **Poor Lighting** (night-time or heavy shadows)
* **Compression Artifacts** from network transmission

Standard detection models run on these raw feeds produce thousands of false positives—such as issuing a helmet violation simply because a helmet wasn't clearly visible in a blurry crop.

---

## 💡 The Solution
SmartVision AI implements a self-healing **Image Quality Preprocessing and Double-Pass Inference Pipeline**:

```mermaid
graph TD
    Input[Camera Feed] --> Quality{Assess Quality}
    Quality -->|Degraded| Enhance[Upscaling, CLAHE, Denoising, Sharpening]
    Quality -->|Clear| Detect[YOLOv8 Detection]
    Enhance --> Detect
    Detect --> DoublePass{Double-Pass Selection}
    DoublePass -->|Keep Best Set| MapCoords[Nested Crop & Re-detect]
    MapCoords --> OCR[License Plate OCR]
    OCR --> Evidence[SQLite Evidence Ledger]
```

### 1. Self-Healing Quality Diagnostics
Every input frame is evaluated for Laplacian variance, luminance, contrast, and dimensions. If issues are found, the system applies **Lanczos 2.0x upscaling**, **LAB-space CLAHE contrast enhancement**, **bilateral denoising**, and **adaptive sharpening**.

### 2. Double-Pass & Comparison Logic
Inference runs on both the raw and enhanced versions. The engine compares the results and automatically selects the enhanced dataset if the count of detected persons or maximum helmet confidence is improved.

### 3. Nested Crop Verification
Standard YOLO models fail to recognize small features on distant objects. To address this, the pipeline crops detected motorcycle boxes, upscales the region by 2.0x, and runs a secondary inference pass using a lower confidence threshold (`conf=0.15`) to extract nested passengers (rider count) and head crops for the helmet compliance classifier.

### 4. Automated Evidence Compilation
Once a violation is verified, the system crops the license plate, runs **EasyOCR** for plate extraction, assigns a secure evidence ID, and saves the record containing the metadata and the base64 annotated image directly to a SQLite database.

---

## 🛠️ The Tech Stack
* **Backend**: FastAPI (Python), YOLOv8 (Ultralytics), EasyOCR, SQLite3, OpenCV, Pillow.
* **Frontend**: React Vite Dashboard styled with Tailwind CSS, supporting real-time canvas overlays and congestion forecasting metrics.

---

## 📈 Verification & Testing
* **Unit Tests**: Full unit assertions covering upscaling coordinates, custom image enhancement, and three-state helmet evaluation configurations are located in `scratch/test_improvements.py`.
* **Endpoint Assertions**: End-to-end endpoint tests are managed via `scratch/test_response_keys.py`.
