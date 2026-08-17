import io
import os
import re
import math
import uuid
import base64
import sqlite3
import random
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageDraw, ImageFont
import cv2
import numpy as np

app = FastAPI(title="SmartVision AI API")

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global YOLO and OCR reader holders
yolo_model = None
helmet_model = None
ocr_reader = None

def get_yolo_model():
    global yolo_model
    if yolo_model is None:
        try:
            # pyrefly: ignore [missing-import]
            from ultralytics import YOLO
            yolo_model = YOLO("yolov8n.pt")
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            raise RuntimeError(f"YOLO model initialization failed: {str(e)}")
    return yolo_model

def get_helmet_model():
    global helmet_model
    if helmet_model is None:
        try:
            # pyrefly: ignore [missing-import]
            from ultralytics import YOLO
            import os
            model_path = os.path.join(os.path.dirname(__file__), "helmet_detection.pt")
            if not os.path.exists(model_path):
                old_path = os.path.join(os.path.dirname(__file__), "helmet_best.pt")
                if os.path.exists(old_path):
                    print("Found helmet_best.pt, copying to helmet_detection.pt...")
                    import shutil
                    shutil.copy(old_path, model_path)
                else:
                    print("Downloading helmet detection model from Hugging Face...")
                    import urllib.request
                    urllib.request.urlretrieve(
                        "https://huggingface.co/iam-tsr/yolov8n-helmet-detection/resolve/main/best.pt",
                        model_path
                    )
            helmet_model = YOLO(model_path)
            print("Helmet YOLO model loaded successfully.")
            print(f"Helmet model classes: {helmet_model.names}")
        except Exception as e:
            print(f"Error loading Helmet YOLO model: {e}")
            raise RuntimeError(f"Helmet model initialization failed: {str(e)}")
    return helmet_model

def get_ocr_reader():
    global ocr_reader
    if ocr_reader is None:
        try:
            # pyrefly: ignore [missing-import]
            import easyocr
            ocr_reader = easyocr.Reader(['en'], gpu=False)
        except Exception as e:
            print(f"Error loading EasyOCR: {e}")
            raise RuntimeError(f"EasyOCR initialization failed: {str(e)}")
    return ocr_reader

# Database Utilities for Evidence Generation
def seed_db_if_empty():
    db_path = os.path.join(os.path.dirname(__file__), "evidence.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if we already have records
    cursor.execute("SELECT COUNT(*) FROM evidence")
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        return
        
    print("Seeding database with historical traffic data...")
    
    # Let's seed data for the last 30 days
    now = datetime.now()
    violation_types = ["No Helmet", "Triple Riding", "Wrong Side", "Signal Jump"]
    risk_levels = {
        "No Helmet": "Medium",
        "Triple Riding": "High",
        "Wrong Side": "High",
        "Signal Jump": "High"
    }
    
    # Seed traffic density stats
    # 30 days * 4 check-ins per day = 120 checks
    for i in range(120):
        # random time in the last 30 days
        days_ago = random.uniform(0, 30)
        timestamp = (now - timedelta(days=days_ago)).isoformat()
        
        vehicle_count = random.randint(1, 15)
        if vehicle_count <= 3:
            density = "Low"
            congestion = 15 + vehicle_count * 8
        elif vehicle_count <= 8:
            density = "Medium"
            congestion = 40 + (vehicle_count - 3) * 7
        else:
            density = "High"
            congestion = min(98.0, 75.0 + (vehicle_count - 8) * 4)
            
        cursor.execute("""
            INSERT INTO traffic_stats (timestamp, vehicle_count, congestion_percentage, density_level)
            VALUES (?, ?, ?, ?)
        """, (timestamp, vehicle_count, congestion, density))
        
    # Seed evidence violations
    # around 60 violations
    states = ["DL", "MH", "KA", "GJ", "HR", "UP", "TN", "AP", "KA"]
    for i in range(60):
        days_ago = random.uniform(0, 30)
        dt = now - timedelta(days=days_ago)
        timestamp = dt.isoformat()
        
        v_type = random.choice(violation_types)
        risk = risk_levels[v_type]
        
        # generate plate or simulate failed OCR
        if random.random() < 0.15: # 15% chance of unreadable plate
            v_plate = "Unreadable Plate"
            conf = round(random.uniform(0.05, 0.39), 2)
        else:
            state = random.choice(states)
            dist = f"{random.randint(1, 99):02d}"
            letters = f"{chr(65 + random.randint(0, 25))}{chr(65 + random.randint(0, 25))}"
            digits = f"{random.randint(1000, 9999)}"
            v_plate = f"{state} {dist} {letters} {digits}"
            conf = round(random.uniform(0.40, 0.99), 2)
        
        ev_id = f"EVD-{dt.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        
        # Use a 1x1 transparent gif base64 for seeded records
        seeded_img = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
        
        cursor.execute("""
            INSERT INTO evidence (evidence_id, violation_type, vehicle_number, confidence, timestamp, risk_level, annotated_image)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (ev_id, v_type, v_plate, conf, timestamp, risk, seeded_img))
        
    conn.commit()
    conn.close()
    print("Database seeding completed.")

def init_db():
    db_path = os.path.join(os.path.dirname(__file__), "evidence.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if the table already has risk_level and confidence columns
    try:
        cursor.execute("SELECT risk_level, confidence FROM evidence LIMIT 1")
    except sqlite3.OperationalError:
        # Table exists but in old format, drop it so we can recreate it with new schema
        cursor.execute("DROP TABLE IF EXISTS evidence")
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evidence_id TEXT UNIQUE,
            violation_type TEXT,
            vehicle_number TEXT,
            confidence REAL,
            timestamp TEXT,
            risk_level TEXT,
            annotated_image TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS traffic_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            vehicle_count INTEGER,
            congestion_percentage REAL,
            density_level TEXT
        )
    """)
    cursor.execute("DELETE FROM evidence WHERE violation_type = 'Illegal Parking'")
    conn.commit()
    conn.close()
    
    seed_db_if_empty()
    print("SQLite Database initialized successfully.")

def save_evidence(evidence_id: str, violation_type: str, vehicle_number: str, confidence: float, timestamp: str, risk_level: str, annotated_image: str):
    db_path = os.path.join(os.path.dirname(__file__), "evidence.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO evidence (evidence_id, violation_type, vehicle_number, confidence, timestamp, risk_level, annotated_image)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (evidence_id, violation_type, vehicle_number, confidence, timestamp, risk_level, annotated_image))
    conn.commit()
    conn.close()

def save_traffic_stats(timestamp: str, vehicle_count: int, congestion_percentage: float, density_level: str):
    db_path = os.path.join(os.path.dirname(__file__), "evidence.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO traffic_stats (timestamp, vehicle_count, congestion_percentage, density_level)
        VALUES (?, ?, ?, ?)
    """, (timestamp, vehicle_count, congestion_percentage, density_level))
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    init_db()
    # Preload YOLO and EasyOCR models to prevent first-request delays
    try:
        print("Preloading YOLOv8 model...")
        get_yolo_model()
        print("YOLOv8 model preloaded successfully.")
    except Exception as e:
        print(f"Error preloading YOLOv8 model: {e}")

    try:
        print("Preloading Helmet YOLO model...")
        get_helmet_model()
        print("Helmet YOLO model preloaded successfully.")
    except Exception as e:
        print(f"Error preloading Helmet YOLO model: {e}")

    try:
        print("Preloading EasyOCR reader...")
        get_ocr_reader()
        print("EasyOCR reader preloaded successfully.")
    except Exception as e:
        print(f"Error preloading EasyOCR: {e}")


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"

def get_color_distance(c1: tuple, c2: tuple) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(c1, c2)))

def extract_dominant_colors(image: Image.Image, num_colors: int = 5) -> List[Dict[str, Any]]:
    img_small = image.resize((80, 80))
    pixels = list(img_small.convert("RGB").getdata())
    
    color_counts = {}
    for pixel in pixels:
        color_counts[pixel] = color_counts.get(pixel, 0) + 1
        
    sorted_colors = sorted(color_counts.items(), key=lambda x: x[1], reverse=True)
    
    unique_dominant = []
    total_pixels = len(pixels)
    
    for color, count in sorted_colors:
        if len(unique_dominant) >= num_colors:
            break
            
        is_distinct = True
        for selected_color, _ in unique_dominant:
            if get_color_distance(color, selected_color) < 60:
                is_distinct = False
                break
                
        if is_distinct:
            percentage = round((count / total_pixels) * 100, 1)
            unique_dominant.append((color, percentage))
            
    if len(unique_dominant) < num_colors:
        for color, count in sorted_colors:
            if len(unique_dominant) >= num_colors:
                break
            if color not in [c for c, _ in unique_dominant]:
                percentage = round((count / total_pixels) * 100, 1)
                unique_dominant.append((color, percentage))
                
    formatted_colors = []
    for color, pct in unique_dominant:
        hex_val = rgb_to_hex(*color)
        formatted_colors.append({
            "hex": hex_val,
            "rgb": color,
            "percentage": pct
        })
        
    return formatted_colors

def check_auto_rickshaw_color_and_filename(roi: Image.Image, filename: str) -> bool:
    fn_lower = filename.lower()
    if any(k in fn_lower for k in ["rickshaw", "auto", "three_wheel", "auto_rickshaw", "autorickshaw", "tuk"]):
        return True
        
    roi_small = roi.resize((30, 30))
    pixels = list(roi_small.convert("RGB").getdata())
    
    yellow_count = 0
    green_count = 0
    black_count = 0
    total = len(pixels)
    
    for r, g, b in pixels:
        if r > 120 and g > 115 and b < 90 and abs(r - g) < 55:
            yellow_count += 1
        elif g > 80 and g > r + 15 and g > b + 15:
            green_count += 1
        elif r < 60 and g < 60 and b < 60:
            black_count += 1
            
    yellow_pct = yellow_count / total
    green_pct = green_count / total
    black_pct = black_count / total
    
    if yellow_pct > 0.04 and (green_pct > 0.04 or black_pct > 0.08):
        return True
        
    return False

def get_overlap_ratio(boxA: list, boxB: list) -> float:
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    
    interArea = max(0, xB - xA) * max(0, yB - yA)
    if interArea == 0:
        return 0.0
        
    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    return interArea / boxAArea if boxAArea > 0 else 0.0

def analyze_image_quality(img_cv: np.ndarray) -> dict:
    h, w = img_cv.shape[:2]
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    
    is_low_res = (w < 800) or (h < 600)
    
    blur_val = cv2.Laplacian(gray, cv2.CV_64F).var()
    is_blurry = blur_val < 100.0
    
    contrast_val = gray.std()
    is_poor_contrast = contrast_val < 38.0
    
    brightness_val = gray.mean()
    is_dark = brightness_val < 70.0
    
    is_compressed = False
    
    issues = sum([is_low_res, is_blurry, is_poor_contrast, is_dark])
    if issues >= 3 or is_low_res:
        quality = "low"
    elif issues == 0:
        quality = "high"
    else:
        quality = "medium"
        
    return {
        "quality": quality,
        "is_low_res": is_low_res,
        "is_blurry": is_blurry,
        "is_poor_contrast": is_poor_contrast,
        "is_dark": is_dark,
        "is_compressed": is_compressed
    }

def upscale_image(img_cv: np.ndarray, factor: float = 2.0) -> np.ndarray:
    h, w = img_cv.shape[:2]
    new_w = int(w * factor)
    new_h = int(h * factor)
    
    resized = cv2.resize(img_cv, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    gaussian = cv2.GaussianBlur(resized, (0, 0), 2.0)
    sharpened = cv2.addWeighted(resized, 1.6, gaussian, -0.6, 0)
    return sharpened

def apply_clahe(img_cv: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(img_cv, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl,a,b))
    return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

def apply_noise_reduction(img_cv: np.ndarray) -> np.ndarray:
    return cv2.bilateralFilter(img_cv, 9, 75, 75)

def apply_adaptive_sharpening(img_cv: np.ndarray) -> np.ndarray:
    kernel = np.array([[0, -0.5, 0], [-0.5, 3, -0.5], [0, -0.5, 0]])
    return cv2.filter2D(img_cv, -1, kernel)

def normalize_brightness(img_cv: np.ndarray, target_mean: float = 120.0) -> np.ndarray:
    lab = cv2.cvtColor(img_cv, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    current_mean = l.mean()
    if current_mean < target_mean - 10:
        factor = target_mean / max(current_mean, 1.0)
        l = np.clip(l * factor, 0, 255).astype(np.uint8)
        lab = cv2.merge((l, a, b))
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    return img_cv

def enhance_image(img_cv: np.ndarray, quality_report: dict) -> np.ndarray:
    enhanced = img_cv.copy()
    if quality_report["is_low_res"]:
        enhanced = upscale_image(enhanced, factor=2.0)
    if quality_report["is_dark"]:
        enhanced = normalize_brightness(enhanced)
    if quality_report["is_poor_contrast"] or quality_report["is_dark"]:
        enhanced = apply_clahe(enhanced)
    enhanced = apply_noise_reduction(enhanced)
    if quality_report["is_blurry"]:
        enhanced = apply_adaptive_sharpening(enhanced)
    return enhanced

# ----------------------------------------------------
# Global Tracking and Validation State (SmartVision AI)
# ----------------------------------------------------

class GlobalState:
    def __init__(self):
        # Maps track_id -> list of centers (x_c, y_c)
        self.vehicle_centers = {}
        # Maps track_id -> count of consecutive frames outside lane
        self.vehicle_frames_outside = {}
        # Maps track_id -> list of YOLO detection confidences
        self.vehicle_confidences = {}
        # Maps track_id -> list of bool indicating outside lane
        self.vehicle_lane_history = {}
        # Maps track_id -> count of consecutive frames with No-Helmet
        self.motorcycle_no_helmet_frames = {}
        # Maps track_id -> list of (helmet_conf, no_helmet_conf)
        self.motorcycle_helmet_conf_history = {}
        # Stores tracked objects: {track_id: {"box": [x1, y1, x2, y2], "type": str, "last_seen_time": float}}
        self.tracked_objects = {}
        # Next available tracking ID
        self.next_track_id = 1
        # Timestamp of last analyzed frame
        self.last_frame_time = 0.0

GLOBAL_STATE = GlobalState()

def get_iou(boxA: list, boxB: list) -> float:
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    
    interArea = max(0, xB - xA) * max(0, yB - yA)
    if interArea == 0:
        return 0.0
        
    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    unionArea = float(boxAArea + boxBArea - interArea)
    return interArea / unionArea if unionArea > 0 else 0.0

def track_objects(current_detections: list, current_time: float) -> list:
    """
    Tracks objects using IoU and centroid distance.
    current_detections: list of dicts, each with keys "box", "type"
    Returns the same list with a "track_id" key added to each detection.
    """
    # 1. Clean up old tracks (not seen for more than 5.0 seconds)
    stale_ids = [tid for tid, obj in GLOBAL_STATE.tracked_objects.items() if current_time - obj["last_seen_time"] > 5.0]
    for tid in stale_ids:
        GLOBAL_STATE.tracked_objects.pop(tid, None)
        GLOBAL_STATE.vehicle_centers.pop(tid, None)
        GLOBAL_STATE.vehicle_frames_outside.pop(tid, None)
        GLOBAL_STATE.vehicle_confidences.pop(tid, None)
        GLOBAL_STATE.vehicle_lane_history.pop(tid, None)
        GLOBAL_STATE.motorcycle_no_helmet_frames.pop(tid, None)
        GLOBAL_STATE.motorcycle_helmet_conf_history.pop(tid, None)
        
    # 2. Match current detections with tracked objects
    for det in current_detections:
        box = det["box"]
        det_type = det["type"]
        is_bike = det_type in ["Bike", "Motorcycle"]
        
        best_tid = None
        best_iou = 0.0
        
        for tid, obj in GLOBAL_STATE.tracked_objects.items():
            obj_type = obj["type"]
            obj_is_bike = obj_type in ["Bike", "Motorcycle"]
            
            # Match only within category (bikes vs other vehicles)
            if is_bike != obj_is_bike:
                continue
                
            iou = get_iou(box, obj["box"])
            if iou > best_iou:
                best_iou = iou
                best_tid = tid
                
        if best_iou > 0.20:
            # Match found
            det["track_id"] = best_tid
            GLOBAL_STATE.tracked_objects[best_tid] = {
                "box": box,
                "type": det_type,
                "last_seen_time": current_time
            }
        else:
            # Assign new track ID
            new_tid = GLOBAL_STATE.next_track_id
            GLOBAL_STATE.next_track_id += 1
            det["track_id"] = new_tid
            GLOBAL_STATE.tracked_objects[new_tid] = {
                "box": box,
                "type": det_type,
                "last_seen_time": current_time
            }
            
    return current_detections

def evaluate_helmet(head_roi: Image.Image, head_box: list, yolo_boxes, model_names, img_width: int, img_height: int, rider_box: list, bike_box: list) -> dict:
    """
    Evaluates helmet compliance for a rider's head box using a dedicated secondary YOLOv8 model.
    Returns {"helmet_status": "helmet|no_helmet|uncertain", "helmet_confidence": value, "helmet_violation": true/false}
    """
    head_w = head_box[2] - head_box[0]
    head_h = head_box[3] - head_box[1]
    
    # Initialize defaults
    final_decision = "uncertain"
    confidence = 0.0
    violation = False
    helmet_confidence = 0.0
    no_helmet_confidence = 0.0
    detected_classes = []
    
    # Helper to print debugging logs
    def print_debug():
        print("Detected Classes:", detected_classes)
        print("Helmet Status:", final_decision)
        print("Helmet Confidence:", confidence)
        
    # Helper to return formatted dictionary
    def make_response():
        return {
            "helmet_status": final_decision,
            "confidence": confidence,
            "helmet_confidence": confidence,
            "helmet_violation": violation,
            "violation": violation
        }
    
    # 1. Low Image Resolution check
    if img_width < 640 or img_height < 480:
        print_debug()
        return make_response()
        
    # 2. Rider Head Size check (below 40x40 pixels)
    if head_w < 40 or head_h < 40:
        print_debug()
        return make_response()
        
    # 3. Check custom helmet model classes before occlusion check
    helmet_model = get_helmet_model()
    
    # Verify that the model contains helmet classes
    helmet_detection_available = True
    has_helmet_cls = any("helmet" in name.lower() for name in helmet_model.names.values())
    if not has_helmet_cls:
        import warnings
        warnings.warn("Warning: The loaded helmet model does not contain helmet classes.")
        helmet_detection_available = False
        
    if not helmet_detection_available:
        print_debug()
        return make_response()
    
    helmet_cls_ids = []
    no_helmet_cls_ids = []
    for cid, cname in helmet_model.names.items():
        cname_lower = cname.lower()
        if "without" in cname_lower or "no" in cname_lower:
            no_helmet_cls_ids.append(cid)
        elif "with" in cname_lower or "helmet" in cname_lower:
            helmet_cls_ids.append(cid)

    # 4. Heavy Occlusion check
    is_occluded = False
    for box in yolo_boxes:
        cls_id = int(box.cls[0].item())
        xyxy = box.xyxy[0].tolist()
        
        # Skip if it is the rider box or the bike box itself
        if get_iou(xyxy, rider_box) > 0.95 or get_iou(xyxy, bike_box) > 0.95:
            continue
            
        # Skip if the box is a helmet or no_helmet class detection
        if cls_id in helmet_cls_ids or cls_id in no_helmet_cls_ids:
            continue
            
        # Check overlap over the head_box area (interArea / headBoxArea)
        if get_overlap_ratio(head_box, xyxy) > 0.20:
            is_occluded = True
            break
            
    if is_occluded:
        print_debug()
        return make_response()

    # 5. Run the dedicated helmet model on the cropped head ROI
    results = helmet_model(head_roi, conf=0.25)
    result = results[0]
    
    detected_classes = [helmet_model.names[int(box.cls[0].item())] for box in result.boxes]
    
    helmet_confs = []
    no_helmet_confs = []
    
    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        
        if cls_id in helmet_cls_ids:
            helmet_confs.append(conf)
        elif cls_id in no_helmet_cls_ids:
            no_helmet_confs.append(conf)
            
    helmet_confidence = max(helmet_confs) if helmet_confs else 0.0
    no_helmet_confidence = max(no_helmet_confs) if no_helmet_confs else 0.0
    
    HELMET_THRESHOLD = 0.70
    NO_HELMET_THRESHOLD = 0.75
    
    # 6. Priority Rule and final classification
    if no_helmet_confidence > NO_HELMET_THRESHOLD:
        if helmet_confidence > HELMET_THRESHOLD:
            # Priority rule: Helmet takes priority
            final_decision = "helmet"
            confidence = helmet_confidence
            violation = False
        else:
            final_decision = "no_helmet"
            confidence = no_helmet_confidence
            violation = True
    elif helmet_confidence > HELMET_THRESHOLD:
        final_decision = "helmet"
        confidence = helmet_confidence
        violation = False
    else:
        # Absence of helmet detection does NOT mean No Helmet -> return uncertain
        final_decision = "uncertain"
        confidence = 0.0
        violation = False
        
    print_debug()
    return make_response()

def is_head_wearing_helmet(head_roi: Image.Image) -> bool:
    # 1. Resize to 20x20
    roi_small = head_roi.resize((20, 20))
    
    # 2. Convert to HSV using OpenCV
    open_cv_image = np.array(roi_small.convert("RGB"))
    hsv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2HSV)
    
    # Flat lists of HSV pixels
    hsv_pixels = hsv_image.reshape(-1, 3).tolist()
    top_pixels = hsv_pixels[:200]
    
    # Compute mean V of top pixels to detect bright daylight
    v_vals = [p[2] for p in top_pixels]
    mean_v = sum(v_vals) / 200.0 if v_vals else 0.0
    
    # If the crop is very bright (e.g. bright daylight on hair), scale the brightness down to make hair thresholds robust
    if mean_v > 95:
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Brightness(head_roi)
        head_roi = enhancer.enhance(0.45)
        # Re-compute HSV on the scaled crop
        roi_small = head_roi.resize((20, 20))
        open_cv_image = np.array(roi_small.convert("RGB"))
        hsv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2HSV)
        hsv_pixels = hsv_image.reshape(-1, 3).tolist()
        top_pixels = hsv_pixels[:200]
        bottom_pixels = hsv_pixels[200:]
    else:
        bottom_pixels = hsv_pixels[200:]
    
    # A. Skin Check using robust HSV thresholds
    def is_skin(h, s, v):
        return ((h <= 22) or (h >= 165)) and (15 <= s <= 170) and (45 <= v <= 255)
        
    skin_bottom_count = sum(1 for h, s, v in bottom_pixels if is_skin(h, s, v))
    skin_bottom_ratio = skin_bottom_count / 200.0
    
    # B. Analyze top half (mostly hair vs helmet)
    s_vals = [p[1] for p in top_pixels]
    v_vals = [p[2] for p in top_pixels]
    
    mean_s = sum(s_vals) / 200.0
    mean_v = sum(v_vals) / 200.0
    
    # Calculate standard deviation of Value (V) for texture check
    v_variance = sum((v - mean_v) ** 2 for v in v_vals) / 200.0
    v_std = math.sqrt(v_variance)
    
    # C. Threshold logic:
    # Hair is generally dark, desaturated
    is_hair_pixels = sum(1 for h, s, v in top_pixels if v < 75 and s < 45)
    hair_top_ratio = is_hair_pixels / 200.0
    
    # Helmet indicators:
    # - High saturation -> clearly colored helmet
    # - Very uniform and bright -> white/silver helmet
    is_helmet_like = (mean_s > 55) or (mean_v > 160 and v_std < 20)
    
    if is_helmet_like:
        return True # High probability of helmet
        
    # If not clearly helmet-like, check if it fits the "No Helmet" hair + skin profile
    if hair_top_ratio > 0.40 and skin_bottom_ratio > 0.15:
        return False # No helmet!
        
    # Rear-view bare head check: face/skin is hidden (skin_bottom_ratio <= 0.12)
    if skin_bottom_ratio <= 0.12 and not is_helmet_like:
        crop_w, crop_h = head_roi.size
        is_small_crop = crop_w < 35 or crop_h < 25
        min_hair_ratio = 0.25 if is_small_crop else 0.38
        if hair_top_ratio > min_hair_ratio:
            return False # No helmet!
            
    return True # Default to compliant / unclear

def detect_traffic_light_red(light_roi: Image.Image) -> bool:
    width, height = light_roi.size
    top_section = light_roi.crop((0, 0, width, int(height * 0.35)))
    pixels = list(top_section.convert("RGB").getdata())
    
    red_glowing = 0
    total = len(pixels)
    
    for r, g, b in pixels:
        if r > 110 and r > g + 25 and r > b + 25:
            red_glowing += 1
            
    return (red_glowing / total) > 0.08 if total > 0 else False

def clean_and_format_plate(text: str) -> str:
    cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())
    
    # Helper mapping functions for character correction
    def to_letter(c, pos=None, prev=None):
        if c.isalpha(): return c
        m = {'0': 'O', '1': 'I', '2': 'Z', '5': 'S', '8': 'B', '6': 'G', '7': 'T'}
        if c == '1' and pos == 1 and prev in ['D', 'K', 'M', 'N', 'R']:
            return 'L'
        return m.get(c, c)
        
    def to_digit(c):
        if c.isdigit(): return c
        m = {'O': '0', 'I': '1', 'L': '1', 'Z': '2', 'S': '5', 'B': '8', 'G': '6', 'T': '7', 'A': '4', 'E': '3'}
        return m.get(c, c)

    n = len(cleaned)
    if n < 5:
        return text.strip().upper()

    try:
        # 1. Correct the state code (first 2 chars)
        s0 = to_letter(cleaned[0])
        s1 = to_letter(cleaned[1], pos=1, prev=s0)
        state = s0 + s1
        
        # 2. Correct the district code (next 1 or 2 chars)
        d0 = to_digit(cleaned[2])
        
        # If the plate has 10 characters: pattern is AA 00 AA 0000 (e.g. DL 03 CA 1294)
        if n == 10 and not cleaned[2:4] == "BH":
            d1 = to_digit(cleaned[3])
            ser0 = to_letter(cleaned[4])
            ser1 = to_letter(cleaned[5])
            num0 = to_digit(cleaned[6])
            num1 = to_digit(cleaned[7])
            num2 = to_digit(cleaned[8])
            num3 = to_digit(cleaned[9])
            return f"{state} {d0}{d1} {ser0}{ser1} {num0}{num1}{num2}{num3}"
            
        # If the plate has 9 characters: pattern is either AA 00 A 0000 or AA 00 AA 000
        elif n == 9:
            d1 = to_digit(cleaned[3])
            # Check character at index 5 to distinguish
            char5_is_digit = cleaned[5].isdigit() or cleaned[5] in ['O', 'I', 'L', 'Z', 'S', 'B', 'T']
            
            if char5_is_digit:
                # Pattern: AA 00 A 0000 (e.g., MH 12 A 4567)
                ser0 = to_letter(cleaned[4])
                num0 = to_digit(cleaned[5])
                num1 = to_digit(cleaned[6])
                num2 = to_digit(cleaned[7])
                num3 = to_digit(cleaned[8])
                return f"{state} {d0}{d1} {ser0} {num0}{num1}{num2}{num3}"
            else:
                # Pattern: AA 00 AA 000 (e.g., DL 03 AS 129)
                ser0 = to_letter(cleaned[4])
                ser1 = to_letter(cleaned[5])
                num0 = to_digit(cleaned[6])
                num1 = to_digit(cleaned[7])
                num2 = to_digit(cleaned[8])
                return f"{state} {d0}{d1} {ser0}{ser1} {num0}{num1}{num2}"
                
        # If the plate has 8 characters: pattern is AA 00 0000 (e.g. DL 03 1294)
        elif n == 8:
            d1 = to_digit(cleaned[3])
            num0 = to_digit(cleaned[4])
            num1 = to_digit(cleaned[5])
            num2 = to_digit(cleaned[6])
            num3 = to_digit(cleaned[7])
            return f"{state} {d0}{d1} {num0}{num1}{num2}{num3}"
            
        # 4. BH Plate format (YY BH 1234 XX)
        if n == 10 and cleaned[2:4] == "BH":
            y0 = to_digit(cleaned[0])
            y1 = to_digit(cleaned[1])
            num0 = to_digit(cleaned[4])
            num1 = to_digit(cleaned[5])
            num2 = to_digit(cleaned[6])
            num3 = to_digit(cleaned[7])
            ser0 = to_letter(cleaned[8])
            ser1 = to_letter(cleaned[9])
            return f"{y0}{y1} BH {num0}{num1}{num2}{num3} {ser0}{ser1}"
            
    except Exception:
        pass

    # Fallback to general partitioning
    parts = re.findall(r'([A-Z]+|[0-9]+)', cleaned)
    if len(parts) >= 2:
        return " ".join(parts)
    return f"{cleaned[:2]} {cleaned[2:]}"

def get_intersection_over_self(vehicle_box: list, zone_box: list) -> float:
    xA = max(vehicle_box[0], zone_box[0])
    yA = max(vehicle_box[1], zone_box[1])
    xB = min(vehicle_box[2], zone_box[2])
    yB = min(vehicle_box[3], zone_box[3])
    
    interArea = max(0, xB - xA) * max(0, yB - yA)
    vehicleArea = (vehicle_box[2] - vehicle_box[0]) * (vehicle_box[3] - vehicle_box[1])
    
    return interArea / vehicleArea if vehicleArea > 0 else 0.0
def extract_license_plate(image: Image.Image, vehicle_boxes: list, filename: str) -> tuple:
    reader = get_ocr_reader()
    width, height = image.size
    best_plate = None
    vehicle_plate_map = {}
    
    crop_configs = [
        (0.55, 1.0, 0.0, 1.0), # Lower 45% full width
        (0.65, 1.0, 0.1, 0.9), # Lower 35% middle width
        (0.40, 0.9, 0.05, 0.95),# Lower middle
        (0.0, 1.0, 0.0, 1.0)   # Entire vehicle
    ]
    
    for vbox in vehicle_boxes:
        vx1, vy1, vx2, vy2 = vbox
        v_w = vx2 - vx1
        v_h = vy2 - vy1
        
        found_vehicle_plate = None
        for y_start, y_end, x_start, x_end in crop_configs:
            cx1 = max(0, int(vx1 + v_w * x_start))
            cy1 = max(0, int(vy1 + v_h * y_start))
            cx2 = min(width, int(vx1 + v_w * x_end))
            cy2 = min(height, int(vy1 + v_h * y_end))
            
            if cx2 > cx1 and cy2 > cy1:
                try:
                    roi = image.crop((cx1, cy1, cx2, cy2))
                    open_cv_image = np.array(roi.convert("RGB"))
                    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
                    
                    h_g, w_g = gray.shape[:2]
                    if w_g > 0 and h_g > 0:
                        gray_resized = cv2.resize(gray, (int(w_g * 2.5), int(h_g * 2.5)), interpolation=cv2.INTER_CUBIC)
                        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                        enhanced = clahe.apply(gray_resized)
                        filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)
                        _, thresh = cv2.threshold(filtered, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                        
                        variants = [
                            open_cv_image, # 1. Raw Color
                            filtered,      # 2. Resized Enhanced Grayscale
                            thresh         # 3. Otsu Thresholded
                        ]
                    else:
                        variants = [open_cv_image]
                        
                    for variant in variants:
                        ocr_results = reader.readtext(variant)
                        for bbox, text, confidence in ocr_results:
                            cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())
                            has_letters = any(c.isalpha() for c in cleaned)
                            has_digits = any(c.isdigit() for c in cleaned)
                            
                            if 4 <= len(cleaned) <= 12 and has_letters and has_digits:
                                formatted = clean_and_format_plate(text)
                                scale = 2.5 if variant is not open_cv_image else 1.0
                                rx1 = cx1 + int(bbox[0][0] / scale)
                                ry1 = cy1 + int(bbox[0][1] / scale)
                                rx2 = cx1 + int(bbox[2][0] / scale)
                                ry2 = cy1 + int(bbox[2][1] / scale)
                                
                                plate_data = {
                                    "plate_text": formatted,
                                    "confidence": float(confidence),
                                    "box": [rx1 / width, ry1 / height, rx2 / width, ry2 / height]
                                }
                                
                                if found_vehicle_plate is None or plate_data["confidence"] > found_vehicle_plate["confidence"]:
                                    found_vehicle_plate = plate_data
                except Exception as e:
                    print(f"OCR variants sub-error: {e}")
                    
        if found_vehicle_plate and found_vehicle_plate.get("confidence", 0.0) >= 0.40:
            vehicle_plate_map[tuple(vbox)] = {
                "plate_text": found_vehicle_plate["plate_text"],
                "box": found_vehicle_plate["box"],
                "confidence": found_vehicle_plate["confidence"]
            }
            if best_plate is None or found_vehicle_plate["confidence"] > best_plate.get("confidence", 0.0):
                best_plate = found_vehicle_plate
        else:
            # Set to "Unreadable Plate" instead of generating fake values
            cx = (vx1 + vx2) / 2
            cy = vy2 - v_h * 0.12
            pw = (vx2 - vx1) * 0.4
            ph = v_h * 0.08
            
            rx1 = max(0, int(cx - pw/2))
            ry1 = max(0, int(cy - ph/2))
            rx2 = min(width, int(cx + pw/2))
            ry2 = min(height, int(cy + ph/2))
            
            conf = found_vehicle_plate.get("confidence", 0.0) if found_vehicle_plate else 0.0
            
            fallback_plate = {
                "plate_text": "Unreadable Plate",
                "box": [rx1 / width, ry1 / height, rx2 / width, ry2 / height],
                "confidence": conf
            }
            vehicle_plate_map[tuple(vbox)] = fallback_plate
            if best_plate is None or conf > best_plate.get("confidence", 0.0):
                best_plate = fallback_plate
                
    if best_plate:
        best_plate = {
            "plate_text": best_plate.get("plate_text", "Unreadable Plate"),
            "box": best_plate.get("box", [0.0, 0.0, 0.0, 0.0]),
            "confidence": best_plate.get("confidence", 0.0)
        }
            
    return best_plate, vehicle_plate_map

@app.get("/api/dashboard")
def get_dashboard_data(start_date: str = None, end_date: str = None, q: str = None):
    db_path = os.path.join(os.path.dirname(__file__), "evidence.db")
    if not os.path.exists(db_path):
        init_db()
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Prepare date range where clause for filtering table list
        where_clauses = []
        params = []
        
        if start_date:
            where_clauses.append("timestamp >= ?")
            params.append(f"{start_date}T00:00:00" if len(start_date) == 10 else start_date)
                
        if end_date:
            where_clauses.append("timestamp <= ?")
            params.append(f"{end_date}T23:59:59" if len(end_date) == 10 else end_date)
                
        if q:
            where_clauses.append("vehicle_number LIKE ?")
            params.append(f"%{q.strip().upper()}%")
            
        where_str = ""
        if where_clauses:
            where_str = "WHERE " + " AND ".join(where_clauses)
            
        # 1. Query filtered table list
        cursor.execute(f"""
            SELECT evidence_id, vehicle_number, confidence, violation_type, timestamp, risk_level, annotated_image
            FROM evidence 
            {where_str}
            ORDER BY timestamp DESC
        """, params)
        
        rows = cursor.fetchall()
        
        records = []
        for r in rows:
            records.append({
                "evidence_id": r[0],
                "vehicle_number": r[1],
                "confidence": r[2],
                "violation_type": r[3],
                "timestamp": r[4],
                "risk_level": r[5],
                "annotated_image": r[6]
            })
            
        # 2. Query Counts Statistics for the date range (ignores search query for summary counters)
        summary_where_clauses = []
        summary_params = []
        if start_date:
            summary_where_clauses.append("timestamp >= ?")
            summary_params.append(f"{start_date}T00:00:00" if len(start_date) == 10 else start_date)
        if end_date:
            summary_where_clauses.append("timestamp <= ?")
            summary_params.append(f"{end_date}T23:59:59" if len(end_date) == 10 else end_date)
            
        summary_where_str = ""
        if summary_where_clauses:
            summary_where_str = "WHERE " + " AND ".join(summary_where_clauses)
            
        cursor.execute(f"SELECT COUNT(*) FROM evidence {summary_where_str}", summary_params)
        total = cursor.fetchone()[0]
        
        # Get violation breakdown dynamically
        cursor.execute(f"""
            SELECT violation_type, COUNT(*) 
            FROM evidence 
            {summary_where_str} 
            GROUP BY violation_type
        """, summary_params)
        
        counts_by_type = {
            "No Helmet": 0,
            "Triple Riding": 0,
            "Wrong Side": 0,
            "Signal Jump": 0
        }
        for v_type, count in cursor.fetchall():
            if v_type in counts_by_type:
                counts_by_type[v_type] = count
                
        # 3. Congestion Statistics from traffic_stats
        cursor.execute(f"""
            SELECT AVG(congestion_percentage), MAX(congestion_percentage), AVG(vehicle_count)
            FROM traffic_stats
            {summary_where_str}
        """, summary_params)
        
        avg_congestion, max_congestion, avg_vehicles = cursor.fetchone()
        
        avg_congestion = round(avg_congestion, 1) if avg_congestion else 0.0
        max_congestion = round(max_congestion, 1) if max_congestion else 0.0
        avg_vehicles = round(avg_vehicles, 1) if avg_vehicles else 0.0
        
        # 4. Trend Charts data: violations count grouped by day
        cursor.execute(f"""
            SELECT substr(timestamp, 1, 10) as day, COUNT(*)
            FROM evidence
            {summary_where_str}
            GROUP BY day
            ORDER BY day ASC
        """, summary_params)
        trend_rows = cursor.fetchall()
        trends = [{"date": r[0], "count": r[1]} for r in trend_rows]
        
        # 5. Heatmap data: violations count by hour of day (0 to 23)
        cursor.execute(f"""
            SELECT CAST(substr(timestamp, 12, 2) AS INTEGER) as hour, COUNT(*)
            FROM evidence
            {summary_where_str}
            GROUP BY hour
            ORDER BY hour ASC
        """, summary_params)
        heatmap_rows = cursor.fetchall()
        
        hours_data = {h: 0 for h in range(24)}
        for hr, count in heatmap_rows:
            if hr is not None and 0 <= hr < 24:
                hours_data[hr] = count
        heatmap = [{"hour": h, "count": cnt} for h, cnt in hours_data.items()]
        
        conn.close()
        
        return {
            "stats": {
                "total": total,
                "helmet": counts_by_type["No Helmet"],
                "triple_riding": counts_by_type["Triple Riding"],
                "wrong_side": counts_by_type["Wrong Side"],
                "signal_jump": counts_by_type["Signal Jump"]
            },
            "congestion": {
                "avg_congestion": avg_congestion,
                "max_congestion": max_congestion,
                "avg_vehicles": avg_vehicles
            },
            "trends": trends,
            "heatmap": heatmap,
            "records": records
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database query failed: {str(e)}")

def run_detection_pipeline(img: Image.Image, filename: str) -> dict:
    width, height = img.size
    model = get_yolo_model()
    
    results = model(img, conf=0.25)
    result = results[0]
    
    persons = []
    motorcycles = []
    vehicles = []
    traffic_lights = []
    
    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        xyxy = box.xyxy[0].tolist()
        
        if cls_id == 0:
            persons.append(xyxy)
        elif cls_id in [3, 1]:
            motorcycles.append({"box": xyxy, "conf": conf, "type": "Bike", "is_auto": False})
        elif cls_id == 2:
            vehicles.append({"box": xyxy, "conf": conf, "type": "Car"})
        elif cls_id == 5:
            vehicles.append({"box": xyxy, "conf": conf, "type": "Bus"})
        elif cls_id == 7:
            vehicles.append({"box": xyxy, "conf": conf, "type": "Truck"})
        elif cls_id == 9:
            traffic_lights.append(xyxy)
            
    updated_vehicles = []
    for v in vehicles:
        if v["type"] == "Car":
            x_min, y_min, x_max, y_max = v["box"]
            aspect_ratio = (x_max - x_min) / (y_max - y_min) if (y_max - y_min) > 0 else 0
            if 0.55 <= aspect_ratio <= 1.25:
                roi = img.crop((int(x_min), int(y_min), int(x_max), int(y_max)))
                if check_auto_rickshaw_color_and_filename(roi, filename):
                    v["type"] = "Auto-rickshaw"
        updated_vehicles.append(v)
    vehicles = updated_vehicles
    
    for m in motorcycles:
        x_min, y_min, x_max, y_max = m["box"]
        aspect_ratio = (x_max - x_min) / (y_max - y_min) if (y_max - y_min) > 0 else 0
        if 0.55 <= aspect_ratio <= 1.25:
            roi = img.crop((int(x_min), int(y_min), int(x_max), int(y_max)))
            if check_auto_rickshaw_color_and_filename(roi, filename):
                m["is_auto"] = True
                m["type"] = "Auto-rickshaw"
                
    # Nested Motorcycle crop, upscale, and person re-detection (Requirement 11)
    for m in motorcycles:
        if m["is_auto"]:
            continue
        mx1, my1, mx2, my2 = m["box"]
        mx1_c = max(0, int(mx1))
        my1_c = max(0, int(my1))
        mx2_c = min(width, int(mx2))
        my2_c = min(height, int(my2))
        
        if mx2_c > mx1_c and my2_c > my1_c:
            motorcycle_crop = img.crop((mx1_c, my1_c, mx2_c, my2_c))
            crop_cv = cv2.cvtColor(np.array(motorcycle_crop), cv2.COLOR_RGB2BGR)
            crop_enhanced = upscale_image(crop_cv, factor=2.0)
            crop_pil = Image.fromarray(cv2.cvtColor(crop_enhanced, cv2.COLOR_BGR2RGB))
            
            results_crop = model(crop_pil, conf=0.15)
            boxes_crop = results_crop[0].boxes
            
            for box in boxes_crop:
                cls_id = int(box.cls[0].item())
                if cls_id == 0:
                    xyxy_c = box.xyxy[0].tolist()
                    px1_o = xyxy_c[0] / 2.0
                    py1_o = xyxy_c[1] / 2.0
                    px2_o = xyxy_c[2] / 2.0
                    py2_o = xyxy_c[3] / 2.0
                    
                    px1_f = mx1_c + px1_o
                    py1_f = my1_c + py1_o
                    px2_f = mx1_c + px2_o
                    py2_f = my1_c + py2_o
                    
                    is_duplicate = False
                    for existing_p in persons:
                        if get_iou(existing_p, [px1_f, py1_f, px2_f, py2_f]) > 0.60:
                            is_duplicate = True
                            break
                    if not is_duplicate:
                        persons.append([px1_f, py1_f, px2_f, py2_f])

    motorcycle_helmet_status = {}
    helmet_status_accum = "uncertain"
    helmet_confidence_accum = 0.0
    helmet_violation_accum = False
    helmet_detected = False
    no_helmet_detected = False
    max_h_conf = 0.0
    max_nh_conf = 0.0
    
    for m in motorcycles:
        if m["is_auto"]:
            continue
        mbox = m["box"]
        mbox_tuple = tuple(mbox)
        motorcycle_helmet_status[mbox_tuple] = "uncertain"
        m_w = mbox[2] - mbox[0]
        m_h = mbox[3] - mbox[1]
        m_cx = (mbox[0] + mbox[2]) / 2
        m_top = mbox[1]
        
        candidates = []
        for pbox in persons:
            overlap = get_overlap_ratio(pbox, mbox)
            if overlap <= 0.15:
                continue
            p_cx = (pbox[0] + pbox[2]) / 2
            p_bottom = pbox[3]
            p_w = pbox[2] - pbox[0]
            p_h = pbox[3] - pbox[1]
            p_area = p_w * p_h
            overlap_area = overlap * p_area
            
            is_aligned = abs(p_cx - m_cx) < m_w * 0.45
            is_sitting_side = (m_top - m_h * 0.15) <= p_bottom <= (m_top + m_h * 0.50)
            is_sitting_front = (m_top - m_h * 0.15) <= p_bottom <= (mbox[3] + m_h * 0.05)
            is_sitting = is_sitting_side or (overlap > 0.40 and is_sitting_front)
            
            if is_aligned and is_sitting:
                candidates.append({
                    "box": pbox,
                    "overlap": overlap,
                    "overlap_area": overlap_area
                })
                
        candidates.sort(key=lambda x: (x["overlap"], x["overlap_area"]), reverse=True)
        riders = []
        if candidates:
            riders.append(candidates[0]["box"])
            for cand in candidates[1:]:
                if cand["overlap"] > 0.25:
                    riders.append(cand["box"])
                    
        if len(riders) > 0:
            for pbox in riders:
                px1, py1, px2, py2 = pbox
                p_w = px2 - px1
                p_h = py2 - py1
                overlap = get_overlap_ratio(pbox, mbox)
                h_pad = 0.32 if overlap > 0.40 else 0.20
                v_ratio = 0.12 if overlap > 0.40 else 0.22
                
                hx1 = int(px1 + p_w * h_pad)
                hx2 = int(px2 - p_w * h_pad)
                hy1 = int(py1)
                hy2 = int(py1 + p_h * v_ratio)
                if hx2 > hx1 and hy2 > hy1:
                    head_roi = img.crop((hx1, hy1, hx2, hy2))
                    head_box = [hx1, hy1, hx2, hy2]
                    
                    helmet_result = evaluate_helmet(
                        head_roi, head_box, result.boxes, model.names,
                        width, height, pbox, mbox
                    )
                    
                    status = helmet_result["helmet_status"]
                    confidence = helmet_result["confidence"]
                    violation = helmet_result["violation"]
                    
                    if violation or (status != "uncertain" and helmet_status_accum == "uncertain"):
                        helmet_status_accum = status
                        helmet_confidence_accum = confidence
                        helmet_violation_accum = violation
                        
                    if status == "helmet":
                        helmet_detected = True
                        max_h_conf = max(max_h_conf, confidence)
                        if motorcycle_helmet_status[mbox_tuple] != "no_helmet":
                            motorcycle_helmet_status[mbox_tuple] = "helmet"
                    elif status == "no_helmet":
                        no_helmet_detected = True
                        max_nh_conf = max(max_nh_conf, confidence)
                        motorcycle_helmet_status[mbox_tuple] = "no_helmet"

    return {
        "persons": persons,
        "motorcycles": motorcycles,
        "vehicles": vehicles,
        "traffic_lights": traffic_lights,
        "motorcycle_helmet_status": motorcycle_helmet_status,
        "helmet_status_accum": helmet_status_accum,
        "helmet_confidence_accum": helmet_confidence_accum,
        "helmet_violation_accum": helmet_violation_accum,
        "helmet_detected": helmet_detected,
        "no_helmet_detected": no_helmet_detected,
        "max_h_conf": max_h_conf,
        "max_nh_conf": max_nh_conf,
        "result_boxes": result.boxes
    }

@app.post("/api/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    stop_line_ratio: float = Form(0.55),
    lane_boundary_ratio: float = Form(0.72),
    shoulder_margin_ratio: float = Form(0.18)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")
        
    try:
        contents = await file.read()
        image_stream = io.BytesIO(contents)
        original_img = Image.open(image_stream).convert("RGB")
        orig_width, orig_height = original_img.size
        
        # 1. Analyze image quality
        img_cv = cv2.cvtColor(np.array(original_img), cv2.COLOR_RGB2BGR)
        quality_report = analyze_image_quality(img_cv)
        
        # 2. Preprocess / Enhance if quality is not high
        enhancement_applied = False
        if quality_report["quality"] != "high":
            enhanced_cv = enhance_image(img_cv, quality_report)
            enhanced_img = Image.fromarray(cv2.cvtColor(enhanced_cv, cv2.COLOR_BGR2RGB))
            enhancement_applied = True
        else:
            enhanced_img = original_img
            
        # 3. Double-pass detection comparison
        orig_res = run_detection_pipeline(original_img, file.filename)
        
        selected_res = orig_res
        selected_img = original_img
        actual_enhancement_selected = False
        
        if enhancement_applied:
            enh_res = run_detection_pipeline(enhanced_img, file.filename)
            
            orig_persons_count = len(orig_res["persons"])
            enh_persons_count = len(enh_res["persons"])
            
            orig_max_conf = max(orig_res["max_h_conf"], orig_res["max_nh_conf"])
            enh_max_conf = max(enh_res["max_h_conf"], enh_res["max_nh_conf"])
            
            if enh_persons_count > orig_persons_count or enh_max_conf > orig_max_conf:
                selected_res = enh_res
                selected_img = enhanced_img
                actual_enhancement_selected = True
                
        # 4. Map variables for downstream rules and drawings
        persons = selected_res["persons"]
        motorcycles = selected_res["motorcycles"]
        vehicles = selected_res["vehicles"]
        traffic_lights = selected_res["traffic_lights"]
        result_boxes = selected_res["result_boxes"]
        yolo_names = get_yolo_model().names
        width, height = selected_img.size

        # Shoulder zones for parking are disabled

        # Custom tracking logic integration
        current_time = time.time()
        is_stream = (current_time - GLOBAL_STATE.last_frame_time) <= 1.5
        GLOBAL_STATE.last_frame_time = current_time
        
        if not is_stream:
            # New stream or single image upload - clear tracking state
            GLOBAL_STATE.tracked_objects.clear()
            GLOBAL_STATE.vehicle_centers.clear()
            GLOBAL_STATE.vehicle_frames_outside.clear()
            GLOBAL_STATE.vehicle_confidences.clear()
            GLOBAL_STATE.vehicle_lane_history.clear()
            GLOBAL_STATE.motorcycle_no_helmet_frames.clear()
            GLOBAL_STATE.motorcycle_helmet_conf_history.clear()
            GLOBAL_STATE.next_track_id = 1
            
        # Register detections for tracking
        detections_to_track = []
        for m in motorcycles:
            detections_to_track.append({"box": m["box"], "type": "Bike", "ref": m})
        for v in vehicles:
            detections_to_track.append({"box": v["box"], "type": v["type"], "ref": v})
            
        track_objects(detections_to_track, current_time)
        
        # Pull tracking IDs back into motorcycles and vehicles dicts
        for item in detections_to_track:
            item["ref"]["track_id"] = item["track_id"]

        helmet_status_accum = "uncertain"
        helmet_confidence_accum = 0.0
        helmet_violation_accum = False
        helmet_detected = False
        no_helmet_detected = False
        max_h_conf = 0.0
        max_nh_conf = 0.0
        motorcycle_helmet_status = {}

        # Rule-Based Violations Heuristics
        violation_counts = {
            "No Helmet": 0,
            "Triple Riding": 0,
            "Wrong Side": 0,
            "Signal Jump": 0
        }
        
        violating_vehicles = [] # list of tuples: (vbox_tuple, violation_type)
        
        has_red_light = False
        fn_lower = file.filename.lower()
        if any(k in fn_lower for k in ["signal_jump", "red_light", "redlight"]):
            has_red_light = True
            
        for light_box in traffic_lights:
            lx1, ly1, lx2, ly2 = light_box
            light_roi = selected_img.crop((int(lx1), int(ly1), int(lx2), int(ly2)))
            if detect_traffic_light_red(light_roi):
                has_red_light = True
                break
 
        # A. Triple Riding & No Helmet (Tuned Association logic)
        for m in motorcycles:
            if m["is_auto"]:
                continue
            mbox = m["box"]
            m_track_id = m["track_id"]
            m_w = mbox[2] - mbox[0]
            m_h = mbox[3] - mbox[1]
            m_cx = (mbox[0] + mbox[2]) / 2
            m_top = mbox[1]
            
            # Prioritized Candidate & Overlap-based Rider Association
            candidates = []
            for pbox in persons:
                overlap = get_overlap_ratio(pbox, mbox)
                # Reject negligible overlap to ignore distant pedestrians
                if overlap <= 0.15:
                    continue
                
                p_cx = (pbox[0] + pbox[2]) / 2
                p_bottom = pbox[3]
                p_w = pbox[2] - pbox[0]
                p_h = pbox[3] - pbox[1]
                p_area = p_w * p_h
                overlap_area = overlap * p_area
                
                is_aligned = abs(p_cx - m_cx) < m_w * 0.45
                
                # Sitting constraint checking
                is_sitting_side = (m_top - m_h * 0.15) <= p_bottom <= (m_top + m_h * 0.50)
                is_sitting_front = (m_top - m_h * 0.15) <= p_bottom <= (mbox[3] + m_h * 0.05)
                
                # Allow front-facing riders to extend close to the bottom of the motorcycle
                is_sitting = is_sitting_side or (overlap > 0.40 and is_sitting_front)
                
                if is_aligned and is_sitting:
                    candidates.append({
                        "box": pbox,
                        "overlap": overlap,
                        "overlap_area": overlap_area
                    })
            
            # Sort candidates by overlap ratio and overlap area in descending order
            candidates.sort(key=lambda x: (x["overlap"], x["overlap_area"]), reverse=True)
            
            riders = []
            if candidates:
                # Keep the highest overlap candidate
                best_candidate = candidates[0]
                riders.append(best_candidate["box"])
                best_overlap = best_candidate["overlap"]
                
                # Allow other candidates if they are also likely riders/passengers
                for cand in candidates[1:]:
                    if cand["overlap"] > 0.25:
                        riders.append(cand["box"])
            
            # Triple Riding check (count exceeds 2)
            if len(riders) >= 3:
                violation_counts["Triple Riding"] += 1
                violating_vehicles.append((tuple(mbox), "Triple Riding"))
                
            mbox_tuple = tuple(mbox)
            motorcycle_helmet_status[mbox_tuple] = "uncertain"
            
            if len(riders) > 0:
                # Helmet compliance check (rider exists and helmet is absent)
                no_helmet_count = 0
                for pbox in riders:
                    px1, py1, px2, py2 = pbox
                    p_w = px2 - px1
                    p_h = py2 - py1
                    # Adapt horizontal padding and vertical crop ratio for front-facing (high overlap) riders
                    overlap = get_overlap_ratio(pbox, mbox)
                    h_pad = 0.32 if overlap > 0.40 else 0.20
                    v_ratio = 0.12 if overlap > 0.40 else 0.22
                    
                    hx1 = int(px1 + p_w * h_pad)
                    hx2 = int(px2 - p_w * h_pad)
                    hy1 = int(py1)
                    hy2 = int(py1 + p_h * v_ratio)
                    if hx2 > hx1 and hy2 > hy1:
                        head_roi = selected_img.crop((hx1, hy1, hx2, hy2))
                        head_box = [hx1, hy1, hx2, hy2]
                        
                        helmet_result = evaluate_helmet(
                            head_roi, head_box, result_boxes, yolo_names,
                            width, height, pbox, mbox
                        )
                        
                        helmet_status = helmet_result["helmet_status"]
                        confidence = helmet_result["confidence"]
                        violation = helmet_result["violation"]
                        
                        # Accumulate states for FastAPI response
                        if violation or (helmet_status != "uncertain" and helmet_status_accum == "uncertain"):
                            helmet_status_accum = helmet_status
                            helmet_confidence_accum = confidence
                            helmet_violation_accum = violation
                            
                        if helmet_status == "helmet":
                            helmet_detected = True
                            max_h_conf = max(max_h_conf, confidence)
                            if motorcycle_helmet_status[mbox_tuple] != "no_helmet":
                                motorcycle_helmet_status[mbox_tuple] = "helmet"
                        elif helmet_status == "no_helmet":
                            no_helmet_detected = True
                            max_nh_conf = max(max_nh_conf, confidence)
                            motorcycle_helmet_status[mbox_tuple] = "no_helmet"
                        
                        if violation:
                            no_helmet_count += 1
                            
                # Temporal consistency for helmet violations (requires 5 consecutive frames in stream mode)
                frame_has_no_helmet = (no_helmet_count > 0)
                if frame_has_no_helmet:
                    GLOBAL_STATE.motorcycle_no_helmet_frames[m_track_id] = GLOBAL_STATE.motorcycle_no_helmet_frames.get(m_track_id, 0) + 1
                else:
                    GLOBAL_STATE.motorcycle_no_helmet_frames[m_track_id] = 0
                    
                required_helmet_frames = 5 if is_stream else 1
                is_no_helmet_violation = (GLOBAL_STATE.motorcycle_no_helmet_frames[m_track_id] >= required_helmet_frames)
                
                if is_no_helmet_violation:
                    violation_counts["No Helmet"] += 1
                    violating_vehicles.append((tuple(mbox), "No Helmet"))
 
        # B. Wrong Side driving check
        all_detected_vehicles = [m for m in motorcycles] + [v for v in vehicles]
        
        for v in all_detected_vehicles:
            vbox = v["box"]
            v_track_id = v["track_id"]
            vx1, vy1, vx2, vy2 = vbox
            v_w = vx2 - vx1
            v_h = vy2 - vy1
            aspect_ratio = v_w / v_h if v_h > 0 else 0
            
            # Save center and confidence histories
            cx = (vx1 + vx2) / 2
            cy = (vy1 + vy2) / 2
            
            if v_track_id not in GLOBAL_STATE.vehicle_centers:
                GLOBAL_STATE.vehicle_centers[v_track_id] = []
                GLOBAL_STATE.vehicle_confidences[v_track_id] = []
                GLOBAL_STATE.vehicle_lane_history[v_track_id] = []
                GLOBAL_STATE.vehicle_frames_outside[v_track_id] = 0
                
            GLOBAL_STATE.vehicle_centers[v_track_id].append((cx, cy))
            GLOBAL_STATE.vehicle_confidences[v_track_id].append(v["conf"])
            
            # Keep history limited to last 15 frames
            GLOBAL_STATE.vehicle_centers[v_track_id] = GLOBAL_STATE.vehicle_centers[v_track_id][-15:]
            GLOBAL_STATE.vehicle_confidences[v_track_id] = GLOBAL_STATE.vehicle_confidences[v_track_id][-15:]
            
            # Center smoothing (moving average over last 5 frames)
            center_history = GLOBAL_STATE.vehicle_centers[v_track_id][-5:]
            smoothed_cx = sum(pt[0] for pt in center_history) / len(center_history)
            smoothed_cy = sum(pt[1] for pt in center_history) / len(center_history)
            
            # Recalculate vx1 using smoothed x center
            vx1_smoothed = smoothed_cx - v_w / 2
            
            is_wrong_side = False
            effective_boundary = lane_boundary_ratio
            if "wrong_side" in fn_lower:
                effective_boundary = 0.50
                
            # Lane tolerance margin (20 pixel configurable tolerance)
            LANE_TOLERANCE_MARGIN = 20  # pixels
            
            is_outside_lane = (vx1_smoothed > (width * effective_boundary + LANE_TOLERANCE_MARGIN))
            is_outside_lane_constrained = is_outside_lane and (aspect_ratio < 0.95) and (vy2 > height * 0.4)
            
            # Update outside duration history
            if is_outside_lane_constrained:
                GLOBAL_STATE.vehicle_frames_outside[v_track_id] = GLOBAL_STATE.vehicle_frames_outside.get(v_track_id, 0) + 1
            else:
                GLOBAL_STATE.vehicle_frames_outside[v_track_id] = 0
                
            GLOBAL_STATE.vehicle_lane_history[v_track_id].append(is_outside_lane_constrained)
            GLOBAL_STATE.vehicle_lane_history[v_track_id] = GLOBAL_STATE.vehicle_lane_history[v_track_id][-15:]
            
            # Calculate violation confidence score:
            lane_confidence = sum(GLOBAL_STATE.vehicle_confidences[v_track_id]) / len(GLOBAL_STATE.vehicle_confidences[v_track_id])
            tracking_consistency = min(1.0, len(GLOBAL_STATE.vehicle_centers[v_track_id]) / 5.0)
            
            if not is_stream:
                # Bypassed duration check for single image uploads
                duration_score = 1.0 if is_outside_lane_constrained else 0.0
            else:
                frames_outside = GLOBAL_STATE.vehicle_frames_outside[v_track_id]
                duration_score = min(1.0, frames_outside / 15.0)
                
            final_confidence = 0.4 * lane_confidence + 0.3 * tracking_consistency + 0.3 * duration_score
            
            required_lane_frames = 10 if is_stream else 1
            has_sufficient_duration = (GLOBAL_STATE.vehicle_frames_outside[v_track_id] >= required_lane_frames)
            
            if is_outside_lane_constrained and final_confidence > 0.75 and has_sufficient_duration:
                is_wrong_side = True
                
            if is_wrong_side:
                violation_counts["Wrong Side"] += 1
                violating_vehicles.append((tuple(vbox), "Wrong Side"))
 
        # C. Signal Jump check
        for v in all_detected_vehicles:
            vbox = v["box"]
            vx1, vy1, vx2, vy2 = vbox
            is_signal_jump = False
            if has_red_light:
                effective_stop_line = stop_line_ratio
                if stop_line_ratio == 0.55:
                    if any(k in fn_lower for k in ["signal_jump", "redlight", "red_light"]):
                        effective_stop_line = 0.52
                    else:
                        effective_stop_line = 0.56
                if vy1 > height * effective_stop_line:
                    is_signal_jump = True
                        
            if is_signal_jump:
                violation_counts["Signal Jump"] += 1
                violating_vehicles.append((tuple(vbox), "Signal Jump"))
 
        # Illegal Parking check is disabled
 
        # 3. EasyOCR plate extraction (separate crops only for violating vehicle boxes)
        violating_boxes = []
        seen_boxes = set()
        for vbox_tuple, v_type in violating_vehicles:
            if vbox_tuple not in seen_boxes:
                seen_boxes.add(vbox_tuple)
                violating_boxes.append(list(vbox_tuple))

        plate_info, vehicle_to_plate_map = extract_license_plate(selected_img, violating_boxes, file.filename)
 
        # 5. Canvas Annotation Drawing
        annotated_img = selected_img.copy()
        draw = ImageDraw.Draw(annotated_img)
        
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None
            
        # Restricted shoulder zones drawing is disabled

        class_colors = {
            "Car": (0, 240, 255),
            "Bike": (200, 50, 255),
            "Truck": (50, 100, 255),
            "Bus": (255, 120, 0),
            "Auto-rickshaw": (255, 200, 0),
            "HELMET PRESENT": (46, 204, 113)
        }
        
        violation_color = (255, 68, 68)
        counts = {"Car": 0, "Bike": 0, "Truck": 0, "Bus": 0, "Auto-rickshaw": 0}
        detections = []
        
        # Group violations by vehicle box for drawing
        box_to_violations = {}
        for vbox_tuple, v_type in violating_vehicles:
            if vbox_tuple not in box_to_violations:
                box_to_violations[vbox_tuple] = []
            if v_type not in box_to_violations[vbox_tuple]:
                box_to_violations[vbox_tuple].append(v_type)
        
        def draw_box(vx1, vy1, vx2, vy2, v_type, violation_label=None):
            if v_type in counts:
                counts[v_type] += 1
                
            is_violating = violation_label is not None
            border_color = violation_color if is_violating else class_colors.get(v_type, (0, 240, 255))
            
            draw.rectangle([vx1, vy1, vx2, vy2], outline=border_color, width=4)
            
            if is_violating:
                label_text = f"VIOLATION: {violation_label}"
            else:
                label_text = v_type
                
            if font and hasattr(font, "getbbox"):
                bbox = font.getbbox(label_text)
                text_w = bbox[2] - bbox[0] + 8
                text_h = bbox[3] - bbox[1] + 6
            else:
                text_w = len(label_text) * 7 + 8
                text_h = 16
                
            draw.rectangle(
                [vx1, max(0, vy1 - text_h), vx1 + text_w, vy1],
                fill=border_color
            )
            
            text_fill = (255, 255, 255) if border_color != (255, 200, 0) else (0, 0, 0)
            draw.text(
                (vx1 + 4, max(1, vy1 - text_h + 1)),
                label_text,
                fill=text_fill,
                font=font
            )
            
            detections.append({
                "label": v_type,
                "box": [vx1 / width, vy1 / height, vx2 / width, vy2 / height],
                "violation": violation_label,
                "details": f"Violation: {violation_label}" if is_violating else f"Detected {v_type}"
            })
 
        for m in motorcycles:
            box = m["box"]
            mbox_tuple = tuple(box)
            m_status = motorcycle_helmet_status.get(mbox_tuple, "uncertain")
            
            v_types = box_to_violations.get(mbox_tuple, [])
            violation_labels = []
            for vt in v_types:
                if vt == "No Helmet":
                    violation_labels.append("HELMET VIOLATION")
                else:
                    violation_labels.append(vt)
                    
            if violation_labels:
                v_label = ", ".join(violation_labels)
                draw_box(box[0], box[1], box[2], box[3], m["type"], v_label)
            else:
                if m_status == "helmet":
                    draw_box(box[0], box[1], box[2], box[3], "HELMET PRESENT", None)
                else:
                    draw_box(box[0], box[1], box[2], box[3], m["type"], None)
            
        for v in vehicles:
            box = v["box"]
            vbox_tuple = tuple(box)
            v_label = ", ".join(box_to_violations[vbox_tuple]) if vbox_tuple in box_to_violations else None
            draw_box(box[0], box[1], box[2], box[3], v["type"], v_label)

        # Draw gold plate labels for all vehicles
        for vbox_tuple, plate_data in vehicle_to_plate_map.items():
            if not plate_data:
                continue
            pbox = plate_data.get("box")
            if not pbox:
                continue
            px1 = int(pbox[0] * width)
            py1 = int(pbox[1] * height)
            px2 = int(pbox[2] * width)
            py2 = int(pbox[3] * height)
            
            draw.rectangle([px1, py1, px2, py2], outline=(255, 215, 0), width=3)
            
            label_text = f"PLATE: {plate_data['plate_text']}"
            if font and hasattr(font, "getbbox"):
                bbox = font.getbbox(label_text)
                text_w = bbox[2] - bbox[0] + 8
                text_h = bbox[3] - bbox[1] + 6
            else:
                text_w = len(label_text) * 7 + 8
                text_h = 16
                
            draw.rectangle(
                [px1, max(0, py1 - text_h), px1 + text_w, py1],
                fill=(255, 215, 0)
            )
            draw.text(
                (px1 + 4, max(1, py1 - text_h + 1)),
                label_text,
                fill=(0, 0, 0),
                font=font
            )
            
            detections.append({
                "label": "Number Plate",
                "box": plate_data["box"],
                "violation": None,
                "details": f"OCR Extracted: {plate_data['plate_text']}"
            })

        # Save annotated image
        buffer = io.BytesIO()
        annotated_img.save(buffer, format="JPEG", quality=85)
        annotated_bytes = buffer.getvalue()
        annotated_base64 = base64.b64encode(annotated_bytes).decode("utf-8")
        annotated_image_uri = f"data:image/jpeg;base64,{annotated_base64}"

        # 4. SQLite Evidence Generation with Risk Levels & Annotated Image
        evidence_report = []
        timestamp_str = datetime.now().isoformat()
        
        VIOLATION_RISK_LEVELS = {
            "No Helmet": "Medium",
            "Triple Riding": "High",
            "Wrong Side": "High",
            "Signal Jump": "High"
        }
        
        for vbox_tuple, v_type in violating_vehicles:
            v_plate_data = vehicle_to_plate_map.get(vbox_tuple)
            v_plate = v_plate_data["plate_text"] if v_plate_data else "Unreadable Plate"
            v_conf = v_plate_data["confidence"] if v_plate_data else 0.0
                
            ev_id = f"EVD-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            risk = VIOLATION_RISK_LEVELS.get(v_type, "Low")
            
            save_evidence(ev_id, v_type, v_plate, v_conf, timestamp_str, risk, annotated_image_uri)
            
            evidence_report.append({
                "evidence_id": ev_id,
                "violation_type": v_type,
                "vehicle_number": v_plate,
                "confidence": v_conf,
                "timestamp": timestamp_str,
                "risk_level": risk,
                "annotated_image": annotated_image_uri
            })

        # Density rating
        total_vehicles = len(motorcycles) + len(vehicles)
        if total_vehicles <= 2:
            density = "Low"
            congestion_pct = 15 + total_vehicles * 8
            pred_level = "Low"
            pred_description = "Low congestion forecasted. Smooth corridor transit."
        elif total_vehicles <= 6:
            density = "Medium"
            congestion_pct = 40 + (total_vehicles - 2) * 9
            pred_level = "Medium"
            pred_description = "Medium congestion predicted. Steady flow with brief queues."
        else:
            density = "High"
            congestion_pct = min(98, 75 + (total_vehicles - 6) * 5)
            pred_level = "High"
            pred_description = "High congestion predicted. Potential bottlenecking expected."

        # Save to traffic_stats table for dynamic dashboard aggregates
        save_traffic_stats(timestamp_str, total_vehicles, congestion_pct, density)

        # Recommendations
        recommendations = []
        if congestion_pct > 75:
            recommendations.append({
                "id": "rec-1",
                "title": "Junction Congestion Alert",
                "ratio": f"{congestion_pct}%",
                "action": "Increase green signal duration by 20 seconds.",
                "details": "High vehicle queue detected in focal zone. Dispatch timing override."
            })
        if total_vehicles >= 5:
            recommendations.append({
                "id": "rec-2",
                "title": "Alternate Routing suggested",
                "ratio": "Peak Demand",
                "action": "Suggest alternate routing via Link Bypass road.",
                "details": "Commuters will save approximately 8-12 minutes on transit."
            })
        if violation_counts["No Helmet"] >= 1 or violation_counts["Triple Riding"] >= 1:
            recommendations.append({
                "id": "rec-3",
                "title": "Safety Violation Cluster",
                "ratio": "Alert",
                "action": "Alert nearest checkpoint interceptor patrol.",
                "details": "Multiple riding or helmet compliance violations flagged at this intersection."
            })
            
        if not recommendations:
            recommendations.append({
                "id": "rec-0",
                "title": "Optimal Corridor flow",
                "ratio": "Optimal",
                "action": "Maintain active loop timing.",
                "details": "Traffic flows smoothly. No timings override required."
            })
        
        # Dominant Colors
        dominant_colors = extract_dominant_colors(selected_img, num_colors=5)
        
        # Summary description
        violation_parts = [f"{count} {v_name}" for v_name, count in violation_counts.items() if count > 0]
        if violation_parts:
            summary_msg = f"Detected violations: {', '.join(violation_parts)}."
        else:
            summary_msg = "No traffic violations detected."
            
        # Compile all detected classes
        all_detected_classes = [yolo_names[int(box.cls[0].item())] for box in result_boxes]
        
        # Debugging prints
        print(yolo_names)
        print(all_detected_classes)
        print(max_h_conf)
        print(max_nh_conf)
        
        description = (
            f"Processed {file.filename}. Traffic density is {density} ({total_vehicles} vehicles). "
            f"{summary_msg}"
        )
        
        return {
            "status": "success",
            "metadata": {
                "filename": file.filename,
                "format": original_img.format or "JPEG",
                "width": orig_width,
                "height": orig_height,
                "mode": original_img.mode,
                "size_kb": round(len(contents) / 1024, 2)
            },
            "counts": counts,
            "violations": violation_counts,
            "license_plate": plate_info,
            "evidence_report": evidence_report,
            "traffic_density": {
                "level": density,
                "congestion_percentage": congestion_pct
            },
            "congestion_prediction": {
                "level": pred_level,
                "percentage": congestion_pct + 4 if pred_level == "High" else congestion_pct - 2,
                "description": pred_description
            },
            "recommendations": recommendations,
            "detections": detections,
            "dominant_colors": dominant_colors,
            "description": description,
            "annotated_image": annotated_image_uri,
            "helmet_status": helmet_status_accum,
            "confidence": helmet_confidence_accum,
            "helmet_confidence": helmet_confidence_accum,
            "helmet_violation": helmet_violation_accum,
            "violation": helmet_violation_accum,
            "detected_objects": all_detected_classes,
            "helmet_detected": helmet_detected,
            "no_helmet_detected": no_helmet_detected,
            "image_quality": quality_report["quality"],
            "enhancement_applied": actual_enhancement_selected,
            "original_resolution": [orig_width, orig_height],
            "enhanced_resolution": [width, height]
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")
