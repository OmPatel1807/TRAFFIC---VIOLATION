import os
import sys
import unittest
from PIL import Image

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(backend_path)

import main
from main import (
    GLOBAL_STATE,
    get_iou,
    track_objects,
    evaluate_helmet,
    get_overlap_ratio
)

class MockBox:
    def __init__(self, xyxy, cls, conf):
        class TensorMock:
            def __init__(self, val):
                self.val = val
            def item(self):
                return self.val
            def tolist(self):
                return self.val
                
        self.xyxy = [TensorMock(xyxy)]
        self.cls = [TensorMock(cls)]
        self.conf = [TensorMock(conf)]

class MockResult:
    def __init__(self, boxes):
        self.boxes = boxes

class MockHelmetModel:
    def __init__(self):
        self.names = {0: "With Helmet", 1: "Without Helmet"}
        self.mock_boxes = []

    def __call__(self, head_roi, conf=0.25):
        return [MockResult(self.mock_boxes)]

# Global mock helmet model
mock_helmet_model = MockHelmetModel()

# Override get_helmet_model so evaluate_helmet uses our mock model
main.get_helmet_model = lambda: mock_helmet_model

class TestImprovements(unittest.TestCase):
    def setUp(self):
        # Reset GLOBAL_STATE before each test
        GLOBAL_STATE.tracked_objects.clear()
        GLOBAL_STATE.vehicle_centers.clear()
        GLOBAL_STATE.vehicle_frames_outside.clear()
        GLOBAL_STATE.vehicle_confidences.clear()
        GLOBAL_STATE.vehicle_lane_history.clear()
        GLOBAL_STATE.motorcycle_no_helmet_frames.clear()
        GLOBAL_STATE.motorcycle_helmet_conf_history.clear()
        GLOBAL_STATE.next_track_id = 1
        GLOBAL_STATE.last_frame_time = 0.0
        # Clear mock helmet detections
        mock_helmet_model.mock_boxes = []

    def test_get_iou(self):
        boxA = [0, 0, 100, 100]
        boxB = [50, 0, 150, 100]
        self.assertAlmostEqual(get_iou(boxA, boxB), 0.3333333, places=5)
        
        boxC = [0, 0, 100, 100]
        boxD = [200, 200, 300, 300]
        self.assertEqual(get_iou(boxC, boxD), 0.0)

    def test_tracking_association(self):
        # Detect 1 motorcycle and 1 car
        detections = [
            {"box": [10, 10, 50, 50], "type": "Bike"},
            {"box": [100, 100, 200, 200], "type": "Car"}
        ]
        
        track_objects(detections, 100.0)
        self.assertEqual(detections[0]["track_id"], 1)
        self.assertEqual(detections[1]["track_id"], 2)

    def test_helmet_evaluation_three_states(self):
        # Test standard dimensions: 1920x1080 resolution, head box 50x50, bike box, rider box
        rider_box = [10, 10, 100, 200]
        bike_box = [10, 150, 100, 300]
        head_box = [20, 20, 70, 70] # 50x50 pixels
        
        dummy_img = Image.new("RGB", (50, 50))
        model_names = {0: "person", 1: "helmet", 2: "no_helmet"}
        
        # Test case 1: Size threshold (< 40x40) -> Uncertain
        small_head_box = [20, 20, 50, 50] # 30x30 pixels
        mock_helmet_model.mock_boxes = []
        res = evaluate_helmet(dummy_img, small_head_box, [], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "uncertain")
        self.assertFalse(res["violation"])
        
        # Test case 2: Low resolution -> Uncertain
        mock_helmet_model.mock_boxes = []
        res = evaluate_helmet(dummy_img, head_box, [], model_names, 500, 400, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "uncertain")
        self.assertFalse(res["violation"])
        
        # Test case 3: Occlusion by another vehicle -> Uncertain
        occluding_box = MockBox([25, 25, 60, 60], 3, 0.90) # Overlaps head_box by more than 20%
        mock_helmet_model.mock_boxes = []
        res = evaluate_helmet(dummy_img, head_box, [occluding_box], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "uncertain")
        self.assertFalse(res["violation"])
        
        # Test case 4: Absence of detection -> Uncertain
        mock_helmet_model.mock_boxes = []
        res = evaluate_helmet(dummy_img, head_box, [], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "uncertain")
        self.assertFalse(res["violation"])
        
        # Test case 5: No-Helmet detected above threshold (0.75) -> no_helmet (violation)
        # Class 1 is "Without Helmet" (no_helmet)
        mock_helmet_model.mock_boxes = [MockBox([22, 22, 68, 68], 1, 0.85)]
        res = evaluate_helmet(dummy_img, head_box, [], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "no_helmet")
        self.assertTrue(res["violation"])
        self.assertTrue(res["helmet_violation"])
        self.assertEqual(res["confidence"], 0.85)
        self.assertEqual(res["helmet_confidence"], 0.85)
        
        # Test case 6: No-Helmet below threshold -> Uncertain (not a violation!)
        # Class 1 is "Without Helmet" (no_helmet)
        mock_helmet_model.mock_boxes = [MockBox([22, 22, 68, 68], 1, 0.70)]
        res = evaluate_helmet(dummy_img, head_box, [], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "uncertain")
        self.assertFalse(res["violation"])
        self.assertFalse(res["helmet_violation"])
        self.assertEqual(res["helmet_confidence"], 0.0)
        
        # Test case 7: Priority Rule (both helmet and no_helmet detected) -> helmet
        # Class 1 is "Without Helmet" (no_helmet), Class 0 is "With Helmet" (helmet)
        mock_helmet_model.mock_boxes = [
            MockBox([22, 22, 68, 68], 1, 0.85),
            MockBox([22, 22, 68, 68], 0, 0.75)
        ]
        res = evaluate_helmet(dummy_img, head_box, [], model_names, 1920, 1080, rider_box, bike_box)
        self.assertEqual(res["helmet_status"], "helmet")
        self.assertFalse(res["violation"])
        self.assertFalse(res["helmet_violation"])
        self.assertEqual(res["confidence"], 0.75)
        self.assertEqual(res["helmet_confidence"], 0.75)

        # Test case 8: Model does not contain helmet classes -> Warns and classifies as uncertain
        import warnings
        invalid_mock_helmet_model = MockHelmetModel()
        # Change class names to not contain "helmet"
        invalid_mock_helmet_model.names = {0: "dog", 1: "cat"}
        # Temporarily mock the model names
        main.get_helmet_model = lambda: invalid_mock_helmet_model
        
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            res = evaluate_helmet(dummy_img, head_box, [], model_names, 1920, 1080, rider_box, bike_box)
            self.assertEqual(res["helmet_status"], "uncertain")
            self.assertFalse(res["violation"])
            self.assertTrue(len(w) > 0)
            self.assertIn("does not contain helmet classes", str(w[0].message))
            
        # Restore mock
        main.get_helmet_model = lambda: mock_helmet_model

    def test_api_analyze_keys(self):
        from fastapi.testclient import TestClient
        import io
        
        # Save original functions
        orig_get_yolo = main.get_yolo_model
        orig_extract_plate = main.extract_license_plate
        orig_save_evidence = main.save_evidence
        orig_save_traffic = main.save_traffic_stats
        
        # Set mocks
        class MockYOLOModel:
            def __init__(self):
                self.names = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck", 9: "traffic light"}
            def __call__(self, img, conf=0.25):
                if img.size[0] >= 200:
                    return [MockResult([MockBox([10, 10, 50, 50], 0, 0.90)])]
                return [MockResult([])]
                
        mock_yolo = MockYOLOModel()
        main.get_yolo_model = lambda: mock_yolo
        main.extract_license_plate = lambda img, boxes, filename: ([], {})
        main.save_evidence = lambda *args, **kwargs: None
        main.save_traffic_stats = lambda *args, **kwargs: None
        
        try:
            client = TestClient(main.app)
            # Create a dummy image
            dummy_img = Image.new("RGB", (100, 100))
            img_byte_arr = io.BytesIO()
            dummy_img.save(img_byte_arr, format='JPEG')
            img_byte_arr.seek(0)
            
            response = client.post(
                "/api/analyze",
                files={"file": ("test.jpg", img_byte_arr, "image/jpeg")},
                data={"stop_line_ratio": "0.55", "lane_boundary_ratio": "0.72", "shoulder_margin_ratio": "0.18"}
            )
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertIn("image_quality", data)
            self.assertIn("enhancement_applied", data)
            self.assertIn("original_resolution", data)
            self.assertIn("enhanced_resolution", data)
            
            # Since it is 100x100, it is low resolution.
            self.assertEqual(data["image_quality"], "low")
            self.assertTrue(data["enhancement_applied"])
            self.assertEqual(data["original_resolution"], [100, 100])
            self.assertEqual(data["enhanced_resolution"], [200, 200]) # 2.0x upscale
            
        finally:
            # Restore original functions
            main.get_yolo_model = orig_get_yolo
            main.extract_license_plate = orig_extract_plate
            main.save_evidence = orig_save_evidence
            main.save_traffic_stats = orig_save_traffic

if __name__ == "__main__":
    unittest.main()

