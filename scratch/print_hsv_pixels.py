import os
import sys
import numpy as np
from PIL import Image
import cv2

image_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782163919603.jpg"

def main():
    if not os.path.exists(image_path):
        print("Image not found")
        return

    original_img = Image.open(image_path).convert("RGB")
    px1, py1, px2, py2 = [53.27294921875, 211.08111572265625, 309.92083740234375, 621.7257690429688]
    p_w = px2 - px1
    p_h = py2 - py1

    # Ratio 0.07 head crop
    hx1 = int(px1 + p_w * 0.20)
    hx2 = int(px2 - p_w * 0.20)
    hy1 = int(py1)
    hy2 = int(py1 + p_h * 0.07)
    
    head_roi = original_img.crop((hx1, hy1, hx2, hy2))
    roi_small = head_roi.resize((20, 20))
    open_cv_image = np.array(roi_small.convert("RGB"))
    hsv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2HSV)
    
    hsv_pixels = hsv_image.reshape(-1, 3).tolist()
    top_pixels = hsv_pixels[:200]
    
    # Print the first 50 top pixels' HSV values
    print("Top 50 pixels HSV values (H, S, V):")
    for i, (h, s, v) in enumerate(top_pixels[:50]):
        print(f"Pixel {i+1:2d}: H={h:3d}, S={s:3d}, V={v:3d}")

if __name__ == "__main__":
    main()
