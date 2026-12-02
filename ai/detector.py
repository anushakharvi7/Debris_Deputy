from ultralytics import YOLO
from backend.config import settings

class Detector:
    def __init__(self):
        self.model = YOLO(settings.MODEL_PATH)

    def predict(self, frame):
        result = self.model.track(frame, persist=True, tracker="bytetrack.yaml", conf=0.10, iou=settings.IOU_THRESHOLD, verbose=False)[0]
        detections = []
        if result.boxes is None:
            return detections
        names = result.names
        for box in result.boxes:
            xyxy = box.xyxy[0].cpu().numpy().tolist()
            cls = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            track_id = int(box.id[0].item()) if box.id is not None else None
            name = str(names.get(cls, cls))
            kind = "person" if name.lower() == "person" else "waste"
            detections.append({"bbox": [int(v) for v in xyxy], "class_name": name, "confidence": conf, "track_id": track_id, "kind": kind})
        return detections
