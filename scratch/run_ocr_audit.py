import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2

# Append backend to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from main import get_ocr_reader, clean_and_format_plate

# Initialize EasyOCR
reader = get_ocr_reader()

def generate_plate_image(text, bg_color=(255, 255, 255), text_color=(0, 0, 0), add_noise=False, rotate=0):
    # Create a plate image (typical aspect ratio 4:1)
    img = Image.new("RGB", (320, 80), bg_color)
    draw = ImageDraw.Draw(img)
    
    # Try loading a standard font, fallback to default
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
        
    # Draw a black border
    draw.rectangle([2, 2, 317, 77], outline=(0, 0, 0), width=3)
    
    # Add IND text on left side like standard plates
    draw.rectangle([5, 5, 25, 75], fill=(0, 50, 200))
    
    # Draw text centered
    # Calculate text dimensions
    if hasattr(font, "getbbox"):
        bbox = font.getbbox(text)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
    else:
        w, h = len(text) * 10, 20
        
    x = 35 + (280 - w) // 2
    y = (80 - h) // 2 - 5
    draw.text((x, y), text, fill=text_color, font=font)
    
    if add_noise:
        # Add a shadow gradient or simple noise
        pixels = img.load()
        for i in range(img.size[0]):
            for j in range(img.size[1]):
                # Add shadow on top half
                if j < 40:
                    r, g, b = pixels[i, j]
                    pixels[i, j] = (max(0, r - 30), max(0, g - 30), max(0, b - 30))
                    
    if rotate != 0:
        img = img.rotate(rotate, expand=True, fillcolor=bg_color)
        
    return img

# Define test cases
test_cases = [
    {"text": "DL 3C AS 1294", "bg": (255, 255, 255), "text_color": (0, 0, 0), "noise": False, "rotate": 0},
    {"text": "MH 12 DE 1432", "bg": (255, 255, 255), "text_color": (0, 0, 0), "noise": False, "rotate": 0},
    {"text": "KA 51 MB 8872", "bg": (255, 215, 0), "text_color": (0, 0, 0), "noise": False, "rotate": 0}, # Commercial Yellow
    {"text": "UP 32 HN 4567", "bg": (255, 255, 255), "text_color": (0, 0, 0), "noise": True, "rotate": 0},  # Low contrast/shadow
    {"text": "GJ 01 XY 9999", "bg": (255, 255, 255), "text_color": (0, 0, 0), "noise": False, "rotate": 3}   # Slanted
]

total_plates = len(test_cases)
correct_plates = 0
total_chars = 0
correct_chars = 0

print("Starting OCR Audit on Generated Indian License Plates...")

for idx, tc in enumerate(test_cases):
    plate_text = tc["text"]
    clean_target = plate_text.replace(" ", "")
    img = generate_plate_image(clean_target, tc["bg"], tc["text_color"], tc["noise"], tc["rotate"])
    
    # Run the same preprocessing as main.py
    open_cv_image = np.array(img.convert("RGB"))
    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
    h_g, w_g = gray.shape[:2]
    
    # Preprocessing
    gray_resized = cv2.resize(gray, (int(w_g * 2.5), int(h_g * 2.5)), interpolation=cv2.INTER_CUBIC)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray_resized)
    filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)
    _, thresh = cv2.threshold(filtered, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Test OCR on raw vs thresholded
    ocr_out = ""
    variants = [open_cv_image, filtered, thresh]
    found = False
    
    for variant in variants:
        results = reader.readtext(variant)
        for bbox, text, confidence in results:
            cleaned = text.replace(" ", "").upper()
            if len(cleaned) >= 5:
                ocr_out = cleaned
                found = True
                break
        if found:
            break
            
    # Clean output to match plate format
    final_output = clean_and_format_plate(ocr_out).replace(" ", "")
    
    # Calculate accuracy
    total_chars += len(clean_target)
    chars_correct = 0
    min_len = min(len(clean_target), len(final_output))
    for i in range(min_len):
        if clean_target[i] == final_output[i]:
            chars_correct += 1
            
    correct_chars += chars_correct
    is_plate_correct = (clean_target == final_output)
    if is_plate_correct:
        correct_plates += 1
        
    print(f"\nPlate {idx+1}:")
    print(f"  Target Text:   {clean_target}")
    print(f"  Recognized:    {final_output}")
    print(f"  Plate Match:   {is_plate_correct}")
    print(f"  Char Accuracy: {chars_correct} / {len(clean_target)}")

print("\n=========================================")
print("OCR AUDIT SUMMARY METRICS")
print("=========================================")
print(f"Total Plates Audited:   {total_plates}")
print(f"Exact Plate Accuracy:   {correct_plates} / {total_plates} ({correct_plates/total_plates*100:.1f}%)")
print(f"Total Characters:       {total_chars}")
print(f"Character Accuracy:     {correct_chars} / {total_chars} ({correct_chars/total_chars*100:.1f}%)")
print("=========================================")
