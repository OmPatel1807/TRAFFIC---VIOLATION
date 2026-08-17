import os
import sys
import numpy as np
from PIL import Image
import cv2

backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

from main import get_yolo_model, get_overlap_ratio

image1_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782166563287.jpg"
image2_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782166570509.jpg"

def audit_image(name, path):
    if not os.path.exists(path):
        print(f"Error: Image {name} not found at {path}")
        return
        
    print(f"\n=========================================")
    print(f"Auditing Image: {name}")
    print(f"=========================================")
    
    img = Image.open(path).convert("RGB")
    width, height = img.size
    print(f"Resolution: {width} x {height}")
    
    model = get_yolo_model()
    results = model(img, conf=0.25)
    result = results[0]
    
    persons = []
    motorcycles = []
    
    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        xyxy = box.xyxy[0].tolist()
        if cls_id == 0:
            persons.append(xyxy)
        elif cls_id in [3, 1]:
            motorcycles.append(xyxy)
            
    print(f"Motorcycles detected: {len(motorcycles)}")
    for idx, m in enumerate(motorcycles):
        print(f"  * Motorcycle {idx+1}: {m}")
        
    print(f"Persons detected: {len(persons)}")
    for idx, p in enumerate(persons):
        print(f"  * Person {idx+1}: {p}")
        
    # Run rider-to-bike association logic
    for m_idx, mbox in enumerate(motorcycles):
        m_w = mbox[2] - mbox[0]
        m_h = mbox[3] - mbox[1]
        m_cx = (mbox[0] + mbox[2]) / 2
        m_top = mbox[1]
        
        candidates = []
        for p_idx, pbox in enumerate(persons):
            overlap = get_overlap_ratio(pbox, mbox)
            p_cx = (pbox[0] + pbox[2]) / 2
            p_bottom = pbox[3]
            
            is_aligned = abs(p_cx - m_cx) < m_w * 0.45
            is_sitting_side = (m_top - m_h * 0.15) <= p_bottom <= (m_top + m_h * 0.50)
            is_sitting_front = (m_top - m_h * 0.15) <= p_bottom <= (mbox[3] + m_h * 0.05)
            is_sitting = is_sitting_side or (overlap > 0.40 and is_sitting_front)
            
            print(f"  - Checking Person {p_idx+1}:")
            print(f"    * Overlap: {overlap:.2f}")
            print(f"    * Centroid offset: {abs(p_cx - m_cx):.2f} (threshold: {m_w * 0.45:.2f}, aligned: {is_aligned})")
            print(f"    * Vert sitting: {p_bottom:.2f} (side-sitting: {is_sitting_side}, front-sitting: {is_sitting_front})")
            print(f"    * Overall Sitting Match: {is_sitting}")
            
            if overlap > 0.15 and is_aligned and is_sitting:
                p_w = pbox[2] - pbox[0]
                p_h = pbox[3] - pbox[1]
                p_area = p_w * p_h
                overlap_area = overlap * p_area
                candidates.append({
                    "p_idx": p_idx,
                    "box": pbox,
                    "overlap": overlap,
                    "overlap_area": overlap_area
                })
                
        # Sort and select riders
        candidates.sort(key=lambda x: (x["overlap"], x["overlap_area"]), reverse=True)
        riders = []
        if candidates:
            best_candidate = candidates[0]
            riders.append(best_candidate)
            best_overlap = best_candidate["overlap"]
            
            for cand in candidates[1:]:
                # Use current threshold of 0.25
                if cand["overlap"] > 0.25:
                    riders.append(cand)
                    
        print(f"  * Associated riders count: {len(riders)}")
        for r in riders:
            print(f"    - Person {r['p_idx']+1} associated (overlap: {r['overlap']:.2f})")

def main():
    audit_image("Image 1", image1_path)
    audit_image("Image 2", image2_path)

if __name__ == "__main__":
    main()
