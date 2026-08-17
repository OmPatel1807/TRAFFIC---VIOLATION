import os
import sys
from PIL import Image, ImageDraw, ImageFont

# Add backend directory to system path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

# pyrefly: ignore [missing-import]
from main import extract_license_plate, get_ocr_reader

# Create a clean white image
width, height = 300, 100
image = Image.new("RGB", (width, height), (255, 255, 255))
draw = ImageDraw.Draw(image)

# Draw noise and random lines to guarantee OCR fails or has extremely low confidence
try:
    font = ImageFont.truetype("arial.ttf", 20)
except:
    font = ImageFont.load_default()

for i in range(0, width, 5):
    draw.line([(i, 0), (i, height)], fill=(128, 128, 128), width=1)
for i in range(0, height, 5):
    draw.line([(0, i), (width, i)], fill=(128, 128, 128), width=1)
draw.text((20, 40), "X Y Z", fill=(50, 50, 50), font=font)

# We will test extract_license_plate
# vehicle boxes contains one box representing the whole image
vehicle_boxes = [[0, 0, width, height]]
filename = "test_low_confidence.jpg"

print("Running OCR on simulated low-contrast plate image...")
best_plate, vehicle_plate_map = extract_license_plate(image, vehicle_boxes, filename)

print("\n--- Test Results ---")
print(f"Best Plate Object: {best_plate}")
print(f"Vehicle Plate Map: {vehicle_plate_map}")

if best_plate:
    print(f"\nPlate Text: {best_plate.get('plate_text')}")
    print(f"Confidence: {best_plate.get('confidence')}")
    
    # Assertions for correct behavior
    if best_plate.get("plate_text") == "Unreadable Plate":
        print("\nSUCCESS: Low confidence correctly resulted in 'Unreadable Plate'!")
    else:
        print("\nWARNING: Plate was read as:", best_plate.get("plate_text"))
else:
    print("\nNo plate detected at all.")
