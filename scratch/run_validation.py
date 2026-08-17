import os
import urllib.request
import urllib.error
import json

# Local URL
url = "http://127.0.0.1:8000/api/analyze"

hero_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "assets", "hero.png"))
bus_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", ".venv", "Lib", "site-packages", "ultralytics", "assets", "bus.jpg"))

images_to_test = []
if os.path.exists(hero_path):
    images_to_test.append(("hero.png", hero_path))
if os.path.exists(bus_path):
    images_to_test.append(("bus.jpg", bus_path))

print(f"Found {len(images_to_test)} images to test via HTTP.")

def send_multipart_request(url, filename, filepath):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    # Read file
    with open(filepath, "rb") as f:
        file_content = f.read()
        
    # Build multipart payload
    parts = []
    
    # File part
    parts.append(f"--{boundary}".encode('utf-8'))
    parts.append(f'Content-Disposition: form-data; name="file"; filename="{filename}"'.encode('utf-8'))
    parts.append(b'Content-Type: image/jpeg')
    parts.append(b'')
    parts.append(file_content)
    
    # Default Form parameters
    form_params = {
        "stop_line_ratio": "0.55",
        "lane_boundary_ratio": "0.58",
        "shoulder_margin_ratio": "0.28"
    }
    
    for k, v in form_params.items():
        parts.append(f"--{boundary}".encode('utf-8'))
        parts.append(f'Content-Disposition: form-data; name="{k}"'.encode('utf-8'))
        parts.append(b'')
        parts.append(str(v).encode('utf-8'))
        
    parts.append(f"--{boundary}--".encode('utf-8'))
    parts.append(b'')
    
    body = b"\r\n".join(parts)
    
    req = urllib.request.Request(url, data=body)
    req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')
    
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8')
    except Exception as e:
        return 500, str(e)

for name, path in images_to_test:
    print(f"\n=========================================")
    print(f"HTTP Post Request for: {name}")
    print(f"=========================================")
    
    code, data = send_multipart_request(url, name, path)
    if code == 200:
        print("Status: SUCCESS")
        print(f"Metadata: {data.get('metadata')}")
        print(f"Counts: {data.get('counts')}")
        print(f"Violations: {data.get('violations')}")
        print(f"License Plate OCR: {data.get('license_plate')}")
        
        # Detailed detections
        print("\nDetections details:")
        for det in data.get('detections', []):
            print(f" - Label: {det.get('label')}, Box: {[round(c, 3) for c in det.get('box')]}, Details: {det.get('details')}")
    else:
        print(f"Status: FAILED (Code {code})")
        print(data)
