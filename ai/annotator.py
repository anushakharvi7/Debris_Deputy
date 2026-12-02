import cv2
from backend.config import settings


def draw(frame, detections, state, event_conf, ground_y=None):

    for d in detections:

        x1, y1, x2, y2 = d["bbox"]

        label = (
            f'{d["kind"]} '
            f'{d["class_name"]} '
            f'{d["confidence"]:.2f}'
        )

        if d["track_id"] is not None:
            label += f' ID:{d["track_id"]}'

        cv2.rectangle(
            frame,
            (int(x1), int(y1)),
            (int(x2), int(y2)),
            (0, 140, 255),
            2
        )

        cv2.putText(
            frame,
            label,
            (int(x1), max(20, int(y1) - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1
        )

    if settings.DEBUG_OVERLAY:

        cv2.rectangle(
            frame,
            (8, 8),
            (440, 78),
            (20, 20, 20),
            -1
        )

        cv2.putText(
            frame,
            f"STATE: {state}",
            (18, 32),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"EVENT CONFIDENCE: {event_conf:.2f}",
            (18, 58),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

    return frame