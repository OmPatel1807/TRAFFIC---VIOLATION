import os
import sys
import numpy as np
from PIL import Image
import cv2
import math

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

# pyrefly: ignore [missing-import]
from main import get_yolo_model, get_overlap_ratio

image_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782163919603.jpg"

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
            
            # For tracing diagnostics: print check details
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

        print(f"\n3. Head Crop and Helmet Detection Stage:")
        for r_idx, pbox_tuple in enumerate(riders):
            p_idx, pbox = pbox_tuple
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

            print(f"    * Rider {r_idx+1} (Person {p_idx+1}) Head Crop:")
            print(f"      - Coordinates: [{hx1}, {hy1}, {hx2}, {hy2}]")
            if hx2 > hx1 and hy2 > hy1:
                crop_w = hx2 - hx1
                crop_h = hy2 - hy1
                print(f"      - Crop Size: {crop_w} x {crop_h} pixels")
                
                # Analyze helmet
                head_roi = original_img.crop((hx1, hy1, hx2, hy2))
                roi_small = head_roi.resize((20, 20))
                open_cv_image = np.array(roi_small.convert("RGB"))
                hsv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2HSV)

                hsv_pixels = hsv_image.reshape(-1, 3).tolist()
                top_pixels = hsv_pixels[:200]
                
                # Compute mean V of top pixels to detect bright daylight
                v_vals_check = [p[2] for p in top_pixels]
                mean_v_check = sum(v_vals_check) / 200.0 if v_vals_check else 0.0
                
                if mean_v_check > 95:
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

                def is_skin(h, s, v):
                    return ((h <= 22) or (h >= 165)) and (15 <= s <= 170) and (45 <= v <= 255)

                skin_bottom_count = sum(1 for h, s, v in bottom_pixels if is_skin(h, s, v))
                skin_bottom_ratio = skin_bottom_count / 200.0

                s_vals = [p[1] for p in top_pixels]
                v_vals = [p[2] for p in top_pixels]

                mean_s = sum(s_vals) / 200.0
                mean_v = sum(v_vals) / 200.0

                v_variance = sum((v - mean_v) ** 2 for v in v_vals) / 200.0
                v_std = math.sqrt(v_variance)

                is_hair_pixels = sum(1 for h, s, v in top_pixels if v < 75 and s < 45)
                hair_top_ratio = is_hair_pixels / 200.0

                is_helmet_like = (mean_s > 55) or (mean_v > 160 and v_std < 20)

                print(f"      - HSV Statistics for Top 50% (Helmet area):")
                print(f"        * Mean Saturation (S): {mean_s:.2f}")
                print(f"        * Mean Value/Brightness (V): {mean_v:.2f}")
                print(f"        * Brightness Std Dev (V_std): {v_std:.2f}")
                print(f"        * Hair Pixel Ratio: {hair_top_ratio:.2f}")
                print(f"      - HSV Statistics for Bottom 50% (Face area):")
                print(f"        * Skin Pixel Ratio: {skin_bottom_ratio:.2f}")
                print(f"      - Decision Flags:")
                print(f"        * is_helmet_like: {is_helmet_like}")
                
                # Final evaluation
                has_helmet = True
                if is_helmet_like:
                    has_helmet = True
                elif hair_top_ratio > 0.40 and skin_bottom_ratio > 0.15:
                    has_helmet = False

                print(f"      - Final Helmet Detected: {has_helmet}")
                print(f"      - Classification: {'No Violation (Wearing Helmet)' if has_helmet else 'VIOLATION (No Helmet)'}")
            else:
                print(f"      - Crop Size: INVALID (hx2 <= hx1 or hy2 <= hy1)")

if __name__ == "__main__":
    trace()
