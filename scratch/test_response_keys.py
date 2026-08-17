import os
import urllib.request
import urllib.error
import json

url = "http://127.0.0.1:8000/api/analyze"
bus_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", ".venv", "Lib", "site-packages", "ultralytics", "assets", "bus.jpg"))

if not os.path.exists(bus_path):
    print("Bus image not found.")
    exit(1)

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
with open(bus_path, "rb") as f:
    file_content = f.read()

parts = [
    f"--{boundary}".encode('utf-8'),
    f'Content-Disposition: form-data; name="file"; filename="bus.jpg"'.encode('utf-8'),
    b'Content-Type: image/jpeg',
    b'',
    file_content,
    f"--{boundary}".encode('utf-8'),
    f'Content-Disposition: form-data; name="stop_line_ratio"'.encode('utf-8'),
    b'',
    b'0.55',
    f"--{boundary}--".encode('utf-8'),
    b''
]

body = b"\r\n".join(parts)
req = urllib.request.Request(url, data=body)
req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')

try:
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode('utf-8'))
        print("Keys present in root:")
        for key in ["detected_objects", "helmet_detected", "no_helmet_detected", "helmet_status", "helmet_confidence", "helmet_violation", "image_quality", "enhancement_applied", "original_resolution", "enhanced_resolution"]:
            print(f" - {key}: {data.get(key)} (Exists: {key in data})")
except Exception as e:
    print(f"Request failed: {e}")
