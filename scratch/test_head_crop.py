import os
import sys
import numpy as np
from PIL import Image, ImageEnhance
import cv2
import math

image_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782163919603.jpg"

def main():
    if not os.path.exists(image_path):
        print("Image not found")
        return

    original_img = Image.open(image_path).convert("RGB")
    px1, py1, px2, py2 = [53.27294921875, 211.08111572265625, 309.92083740234375, 621.7257690429688]
    p_w = px2 - px1
    p_h = py2 - py1

    h_paddings = [0.20, 0.25, 0.30, 0.35]
    v_ratios = [0.08, 0.10, 0.12, 0.14]
    brightness_factors = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
    
    print("All successful combinations:")
    for h_pad in h_paddings:
        for v_ratio in v_ratios:
            for b_factor in brightness_factors:
                hx1 = int(px1 + p_w * h_pad)
                hx2 = int(px2 - p_w * h_pad)
                hy1 = int(py1)
                hy2 = int(py1 + p_h * v_ratio)
                
                head_roi = original_img.crop((hx1, hy1, hx2, hy2))
                
                # Apply brightness enhancement
                enhancer = ImageEnhance.Brightness(head_roi)
                head_roi = enhancer.enhance(b_factor)
                
                # Analyze HSV
                roi_small = head_roi.resize((20, 20))
                open_cv_image = np.array(roi_small.convert("RGB"))
                hsv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2HSV)
                
                hsv_pixels = hsv_image.reshape(-1, 3).tolist()
                top_pixels = hsv_pixels[:200]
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
                
                has_helmet = True
                if is_helmet_like:
                    has_helmet = True
                elif hair_top_ratio > 0.40 and skin_bottom_ratio > 0.15:
                    has_helmet = False
                    
                if not has_helmet:
                    print(f"H_pad={h_pad:.2f}, V_ratio={v_ratio:.2f}, Bright={b_factor:.1f} | Mean S: {mean_s:.1f}, Mean V: {mean_v:.1f}, Hair Ratio: {hair_top_ratio:.2f}, Skin Ratio: {skin_bottom_ratio:.2f}")

if __name__ == "__main__":
    main()
