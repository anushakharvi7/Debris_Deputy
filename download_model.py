from pathlib import Path
from ultralytics import YOLO
root=Path(__file__).resolve().parent
model_path=root/"models"/"yolov8n.pt"
model_path.parent.mkdir(exist_ok=True)
print("Downloading/loading YOLOv8n...")
YOLO("yolov8n.pt")
print("Model cache ready. If yolov8n.pt is not in models/, copy it there or set MODEL_PATH.")
