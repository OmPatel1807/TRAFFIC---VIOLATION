import os
import sys
import numpy as np
from PIL import Image
import cv2
import math

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

from main import get_yolo_model, get_overlap_ratio

image_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782165706669.jpg"

def trace():
    if not os.path.exists(image_path):
        print(f"Error: Image not found at {image_path}")
        return

    original_img = Image.open(image_path).convert("RGB")
    width, height = original_img.size
    print(f"Image Resolution: {width} x {height}")

    # Load YOLO
    model = get_yolo_model()
    results = model(original_img, conf=0.25)
    result = results[0]

    persons = []
    motorcycles = []

    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        xyxy = box.xyxy[0].tolist()

        if cls_id == 0:
            persons.append(xyxy)
        elif cls_id in [3, 1]:
            motorcycles.append(xyxy)

    print(f"\n1. YOLO Detection Stage:")
    print(f"  - Detected Motorcycles count: {len(motorcycles)}")
    for idx, mbox in enumerate(motorcycles):
        print(f"    * Motorcycle {idx+1}: {mbox}")
    print(f"  - Detected Persons count: {len(persons)}")
    for idx, pbox in enumerate(persons):
        print(f"    * Person {idx+1}: {pbox}")

    print(f"\n2. Rider-to-Bike Association Stage:")
    for m_idx, mbox in enumerate(motorcycles):
        m_w = mbox[2] - mbox[0]
        m_h = mbox[3] - mbox[1]
        m_cx = (mbox[0] + mbox[2]) / 2
        m_top = mbox[1]

        # Prioritized Candidate & Overlap-based Rider Association
        candidates = []
        for p_idx, pbox in enumerate(persons):
            overlap = get_overlap_ratio(pbox, mbox)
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
            
            print(f"    * Checking Person {p_idx+1} against Motorcycle {m_idx+1}:")
            print(f"      - Box overlap ratio: {overlap:.2f} (min threshold: 0.15)")
            print(f"      - Centroid offset: {abs(p_cx - m_cx):.2f} (threshold: {m_w * 0.45:.2f}, aligned: {is_aligned})")
            print(f"      - Vert sitting: {p_bottom:.2f} (side-sitting: {is_sitting_side}, front-sitting: {is_sitting_front})")
            print(f"      - Overall Sitting match: {is_sitting}")
            
            if overlap > 0.15 and is_aligned and is_sitting:
                candidates.append({
                    "p_idx": p_idx,
                    "box": pbox,
                    "overlap": overlap,
                    "overlap_area": overlap_area
                })
        
        # Sort candidates by overlap ratio and overlap area
        candidates.sort(key=lambda x: (x["overlap"], x["overlap_area"]), reverse=True)
        
        riders = []
        if candidates:
            best_candidate = candidates[0]
            riders.append((best_candidate["p_idx"], best_candidate["box"]))
            best_overlap = best_candidate["overlap"]
            print(f"      -> Best candidate chosen: Person {best_candidate['p_idx']+1} (overlap: {best_overlap:.2f})")
            
            for cand in candidates[1:]:
                if cand["overlap"] > 0.25:
                    riders.append((cand["p_idx"], cand["box"]))
                    print(f"      -> Additional candidate chosen: Person {cand['p_idx']+1} (overlap: {cand['overlap']:.2f})")
                else:
                    print(f"      -> Candidate rejected: Person {cand['p_idx']+1} (overlap: {cand['overlap']:.2f})")

        print(f"  - Total Associated Riders for Motorcycle {m_idx+1}: {len(riders)}")
        
        # Triple riding decision logic
        is_triple = len(riders) >= 3
        print(f"  - Triple Riding Violation Detected: {is_triple}")

if __name__ == "__main__":
    trace()
