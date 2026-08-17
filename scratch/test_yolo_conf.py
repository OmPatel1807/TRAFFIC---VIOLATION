import os
import sys
from PIL import Image

backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

# pyrefly: ignore [missing-import]
from main import get_yolo_model

image2_path = r"C:\Users\dhyey\.gemini\antigravity-ide\brain\b39f0e8c-9622-441e-825b-aaab32640f36\media__1782166570509.jpg"

def main():
    if not os.path.exists(image2_path):
        print("Image 2 not found")
        return
        
    img = Image.open(image2_path).convert("RGB")
    model = get_yolo_model()
    
    confs = [0.15, 0.20, 0.25]
    for c in confs:
        print(f"\nYOLO with conf={c}:")
        results = model(img, conf=c)
        result = results[0]
        persons = 0
        bikes = 0
        for box in result.boxes:
            cls_id = int(box.cls[0].item())
            if cls_id == 0:
                persons += 1
            elif cls_id in [3, 1]:
                bikes += 1
        print(f"  Detected persons: {persons}, bikes: {bikes}")

if __name__ == "__main__":
    main()
