from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import requests
import base64
import os
from datetime import datetime
from .sms_alerts import send_defect_detection_alert
from dotenv import load_dotenv

load_dotenv()

YOLO_API_KEY = os.environ.get('YOLO_API_KEY', '')
YOLO_API_URL = os.environ.get('YOLO_API_URL', '')



USE_LOCAL_MODEL = False 

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_MODEL_PATH = os.path.join(BASE_DIR, "best.pt")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def detect_defects(request):
    """
    Endpoint to detect defects in solar panel images using YOLO
    
    Expected request:
    - image: uploaded image file
    - OR
    - image_base64: base64 encoded image string
    
    Returns:
    - detections: list of detected defects with bounding boxes
    - confidence scores
    - image with annotations
    """
    
    try:
        
        if 'image' in request.FILES:
            image_file = request.FILES['image']
            
           
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"panel_{timestamp}_{image_file.name}"
            filepath = default_storage.save(f'uploads/{filename}', ContentFile(image_file.read()))
            full_path = default_storage.path(filepath)
            
        elif 'image_base64' in request.data:
            
            image_base64 = request.data['image_base64']
            
            full_path = save_base64_image(image_base64)
        else:
            return Response({"error": "No image provided"}, status=400)
        
        
        if USE_LOCAL_MODEL:
            results = detect_with_local_model(full_path)
        else:
            results = detect_with_api(full_path)
        
        
        if results.get('success') and results.get('total_defects', 0) > 0:
            send_defect_detection_alert(
                results['total_defects'],
                results['detections']
            )
        
       
        if os.path.exists(full_path):
            os.remove(full_path)
        
        return Response(results)
        
    except Exception as e:
        return Response({"error": str(e)}, status=500)


def detect_with_api(image_path):
    """
    Detect defects using YOLO API (Roboflow, Ultralytics, etc.)
    """
    
    try:
       
        params = {
            'api_key': YOLO_API_KEY,
            'confidence': 40,
            'overlap': 30
        }
        
    
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        full_url = f"{YOLO_API_URL}?{query_string}"
        
        print(f"Calling Roboflow URL: {full_url}")
        
        with open(image_path, 'rb') as image_file:
            response = requests.post(
                full_url,
                files={'file': image_file},
                headers={}
            )
        
        print(f"Roboflow API Status: {response.status_code}")
        print(f"Roboflow Response: {response.text[:500]}")
        
        if response.status_code == 200:
            data = response.json()
            
            
            detections = parse_yolo_results(data)
            
            return {
                'success': True,
                'detections': detections,
                'total_defects': len(detections),
                'timestamp': datetime.now().isoformat()
            }
        else:
            error_msg = f"Roboflow API Error {response.status_code}: {response.text}"
            print(error_msg)
            raise Exception(error_msg)
            
    except Exception as e:
        print(f"Detection error: {str(e)}")
        raise e



def detect_with_local_model(image_path):
    """
    Detect defects using local YOLO model
    Requires: pip install ultralytics
    """
    try:
        from ultralytics import YOLO
        
       
        model = YOLO(LOCAL_MODEL_PATH)
        
        
        print(f"Running inference on: {image_path}")
        results = model(image_path, conf=0.25) 
        
        
        detections = []
        if len(results) > 0:
            print(f"Detections found: {len(results[0].boxes)}")
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    class_name = result.names[cls]
                    
                    print(f"Found {class_name} at [{x1}, {y1}, {x2}, {y2}] ({conf:.2f})")
                    
                    detection = {
                        'class': class_name,
                        'confidence': conf,
                        'bbox': [x1, y1, x2, y2],
                    }
                    detections.append(detection)
        else:
            print("No detections found.")
        
        return {
            'success': True,
            'detections': detections,
            'total_defects': len(detections),
            'timestamp': datetime.now().isoformat()
        }
        
    except ImportError:
        raise Exception("Ultralytics not installed. Run: pip install ultralytics")
    except Exception as e:
        raise Exception(f"Local model error: {str(e)}")


def parse_yolo_results(api_response):
    """
    Parse YOLO API response to standard format
    Adjust this based on your API response structure
    """
    
    detections = []
    
    if 'predictions' in api_response:
        for pred in api_response['predictions']:
            detection = {
                'class': pred.get('class', 'unknown'),
                'confidence': pred.get('confidence', 0),
                'bbox': [
                    pred.get('x', 0) - pred.get('width', 0) / 2,  # x1
                    pred.get('y', 0) - pred.get('height', 0) / 2,  # y1
                    pred.get('x', 0) + pred.get('width', 0) / 2,  # x2
                    pred.get('y', 0) + pred.get('height', 0) / 2,  # y2
                ]
            }
            detections.append(detection)
    
    return detections


def save_base64_image(base64_string):
    """
    Save base64 encoded image to temporary file
    """
    import io
    from PIL import Image
    
    
    if ',' in base64_string:
        base64_string = base64_string.split(',')[1]
    
    
    image_data = base64.b64decode(base64_string)
    
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"panel_{timestamp}.jpg"
    filepath = default_storage.save(f'uploads/{filename}', ContentFile(image_data))
    
    return default_storage.path(filepath)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_detection_history(request):
   
    
   
    
    history = [
        {
            'id': 1,
            'timestamp': '2024-01-20T10:30:00',
            'total_defects': 3,
            'severity': 'medium',
            'defect_types': ['crack', 'hotspot', 'soiling']
        },
        {
            'id': 2,
            'timestamp': '2024-01-19T15:20:00',
            'total_defects': 1,
            'severity': 'low',
            'defect_types': ['soiling']
        }
    ]
    
    return Response({
        'history': history,
        'total_inspections': len(history)
    })
