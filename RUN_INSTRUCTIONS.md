# Instructions to Run SmartVision AI Locally

Follow this step-by-step guide to configure and launch the **SmartVision AI** automated traffic violation detection and enforcement system.

---

## 📋 System Prerequisites
Before starting, ensure your machine has the following tools installed:
1. **Python**: Version `3.10` or `3.11`.
2. **Node.js**: Version `18` or higher and **npm**.
3. **SQLite**: (No configuration needed, SQLite3 is packaged with standard Python installations).

---

## 1️⃣ Launch the FastAPI Python Backend

Open a terminal or PowerShell prompt, navigate to the `backend` folder, set up a virtual environment, install requirements, and run uvicorn:

```powershell
# 1. Navigate to the backend folder
cd traffic_violation_detector/backend

# 2. Initialize a Python virtual environment
python -m venv .venv

# 3. Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\activate.ps1
# macOS/Linux (Bash/Zsh):
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
pip install httpx

# 5. Start the FastAPI backend server
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```
* **Database & Weights**: On initial boot, the server will check for the SQLite file `evidence.db`. If it does not exist, it will automatically initialize the database schemas and populate 30 days of historical traffic logs. The server will also preload weights offline copy (`yolov8n.pt`).
* **API Documentation**: Once running, visit the interactive Swagger API documentation at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

---

## 2️⃣ Launch the React Web Dashboard

Open a **second** terminal window, navigate to the `frontend` folder, install Node packages, and launch Vite:

```bash
# 1. Navigate to the frontend directory
cd traffic_violation_detector/frontend

# 2. Install package dependencies
npm install

# 3. Start development server
npm run dev
```
* **Access Dashboard**: Open your web browser and navigate to: [http://localhost:5173/](http://localhost:5173/). The React application will connect to the backend server automatically.

---

## 🧪 Verification & Testing Scripts

We have provided test suites under the `scratch/` folder to validate underlying pipeline functions offline:

* **Automated Unit Tests**:
  Runs assertions covering image enhancements, mapping upscaling coordinates, and three-state helmet evaluation rules:
  ```bash
  .\backend\.venv\Scripts\python.exe scratch/test_improvements.py
  ```
* **Endpoint Keys Validation**:
  Checks that API responses from the running FastAPI server include quality metrics at the payload root:
  ```bash
  .\backend\.venv\Scripts\python.exe scratch/test_response_keys.py
  ```
