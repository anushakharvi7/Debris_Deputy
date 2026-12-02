import cv2
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from imagehash import phash

from backend.config import settings
from backend.database import db
from backend.telegram import send_incident

from ai.detector import Detector
from ai.disposal_detector import DisposalDetector
from ai.annotator import draw


ROOT = Path(__file__).resolve().parents[1]

SNAP = ROOT / "snapshots"

SNAP.mkdir(exist_ok=True)


class SurveillanceEngine:

    def __init__(self):

        self.cap = None

        self.thread = None

        self.running = False

        self.latest = None

        self.lock = threading.Lock()

        self.detector = None

        self.eventer = DisposalDetector()

        self.last_incident = None

        self.error = ""

        self.started = False

    # ======================================================
    # START
    # ======================================================

    def start(self):

        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(
            target=self._loop,
            daemon=True
        )

        self.thread.start()

    # ======================================================
    # OPEN CAMERA
    # ======================================================

    def _open(self):

        src = settings.CAMERA_SOURCE

        try:
            src = int(src)
        except Exception:
            pass

        if isinstance(src, int):

            self.cap = cv2.VideoCapture(
                src,
                cv2.CAP_DSHOW
            )

        else:

            self.cap = cv2.VideoCapture(
                src
            )

        self.cap.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            1280
        )

        self.cap.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            720
        )

    # ======================================================
    # MAIN LOOP
    # ======================================================

    def _loop(self):

        try:

            self.detector = Detector()

        except Exception as exc:

            self.error = (
                f"Model error: {exc}"
            )

            self.running = False

            return

        self._open()

        self.started = True

        while self.running:

            ok, frame = self.cap.read()

            if not ok:

                self.error = (
                    "Camera frame unavailable"
                )

                time.sleep(0.5)

                self._open()

                continue

            try:

                # --------------------------------------------------
                # YOLO + ByteTrack
                # --------------------------------------------------

                detections = (
                    self.detector.predict(frame)
                )

                persons = [
                    detection
                    for detection in detections
                    if detection["kind"] == "person"
                ]

                wastes = [
                    detection
                    for detection in detections
                    if detection["kind"] == "waste"
                ]

                # --------------------------------------------------
                # Disposal detection
                #
                # IMPORTANT:
                # Pass the actual current frame.
                # --------------------------------------------------

                event, ground_y = (
                    self.eventer.update(
                        persons,
                        wastes,
                        frame.shape,
                        frame
                    )
                )

                # --------------------------------------------------
                # Incident confirmed
                # --------------------------------------------------

                if event:

                    print(
                        "[CAMERA] DISPOSAL EVENT RECEIVED:",
                        event
                    )

                    incident_frame = (
                        event.get("snapshot_frame")
                    )

                    if incident_frame is None:

                        print(
                            "[CAMERA] snapshot_frame is None, "
                            "using current frame"
                        )

                        incident_frame = frame

                    print(
                        "[CAMERA] Calling _incident()..."
                    )

                    self._incident(
                        incident_frame,
                        event
                    )

                    print(
                        "[CAMERA] _incident() finished."
                    )

                # --------------------------------------------------
                # Draw live detections
                # --------------------------------------------------

                frame = draw(
                    frame,
                    detections,
                    self.eventer.state,
                    self.eventer.last_event_conf,
                    ground_y
                )

                with self.lock:

                    self.latest = frame

                    self.error = ""

            except Exception as exc:

                self.error = str(exc)

                print(
                    f"[CAMERA] Loop error: {exc}"
                )

                with self.lock:

                    self.latest = frame

        if self.cap:

            self.cap.release()

    # ======================================================
    # CREATE INCIDENT
    # ======================================================

    def _incident(
        self,
        frame,
        event
    ):

        print(
            "[INCIDENT] Starting incident processing..."
        )

        timestamp = datetime.now(
            timezone.utc
        )

        filename = (
            timestamp.strftime(
                "%Y%m%d_%H%M%S_%f"
            )
            + ".jpg"
        )

        path = SNAP / filename

        print(
            f"[INCIDENT] Snapshot path: {path}"
        )

        # --------------------------------------------------
        # Create evidence image
        # --------------------------------------------------

        annotated = frame.copy()

        cv2.putText(
            annotated,
            "DISPOSAL INCIDENT DETECTED",
            (20, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 140, 255),
            2
        )

        cv2.putText(
            annotated,
            f"Area: {settings.AREA_NAME}",
            (20, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.putText(
            annotated,
            timestamp.astimezone().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            (20, 168),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        # --------------------------------------------------
        # Save snapshot
        # --------------------------------------------------

        saved = cv2.imwrite(
            str(path),
            annotated
        )

        print(
            f"[INCIDENT] cv2.imwrite result: {saved}"
        )

        print(
            f"[INCIDENT] Snapshot exists: {path.exists()}"
        )

        if not saved or not path.exists():

            self.error = (
                f"Snapshot save failed: {path}"
            )

            print(
                f"[INCIDENT] ERROR: {self.error}"
            )

            return

        self.error = (
            f"Snapshot saved: {path.name}"
        )

        print(
            f"[INCIDENT] Snapshot saved successfully: "
            f"{path}"
        )

        # --------------------------------------------------
        # Duplicate check
        # --------------------------------------------------

        duplicate = db.duplicate(path)

        print(
            f"[INCIDENT] Duplicate result: {duplicate}"
        )

        if duplicate:

            print(
                "[INCIDENT] Duplicate snapshot detected. "
                "Deleting snapshot."
            )

            try:

                path.unlink()

                print(
                    "[INCIDENT] Duplicate snapshot deleted."
                )

            except Exception as exc:

                print(
                    f"[INCIDENT] Failed to delete duplicate: {exc}"
                )

            return

        # --------------------------------------------------
        # Image hash
        # --------------------------------------------------

        image_hash = str(
            phash(
                Image.open(path)
            )
        )

        print(
            f"[INCIDENT] Image hash: {image_hash}"
        )

        # --------------------------------------------------
        # MongoDB incident
        # --------------------------------------------------

        print(
            "[INCIDENT] Creating MongoDB incident..."
        )

        incident_id = (
            db.create_incident(
                {
                    "camera_id":
                        settings.CAMERA_ID,

                    "area":
                        settings.AREA_NAME,

                    "image_path":
                        str(path),

                    "image_hash":
                        image_hash,

                    "event_confidence":
                        event[
                            "event_confidence"
                        ],

                    "person_track_id":
                        event[
                            "person"
                        ][
                            "track_id"
                        ],

                    "waste_track_id":
                        event[
                            "waste"
                        ][
                            "track_id"
                        ],

                    "waste_class":
                        event[
                            "waste"
                        ][
                            "class_name"
                        ],

                    "event_type":
                        "garbage_disposal",

                    "ground_frame":
                        event.get(
                            "ground_frame"
                        )
                }
            )
        )

        print(
            f"[INCIDENT] MongoDB incident ID: {incident_id}"
        )

        self.last_incident = incident_id

        # --------------------------------------------------
        # Telegram notification
        # --------------------------------------------------

        if incident_id:

            message = (
                "Debris Deputy Incident\n"
                f"Area: {settings.AREA_NAME}\n"
                f"Object: "
                f"{event['waste']['class_name']}\n"
                f"Event confidence: "
                f"{event['event_confidence']:.2f}\n"
                f"Time: "
                f"{timestamp.astimezone().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Incident ID: {incident_id}"
            )

            print(
                "[INCIDENT] Sending Telegram notification..."
            )

            telegram_result = send_incident(
                path,
                incident_id,
                message
            )

            print(
                f"[INCIDENT] Telegram result: "
                f"{telegram_result}"
            )

        else:

            print(
                "[INCIDENT] Telegram skipped because "
                "MongoDB incident ID is None."
            )

        print(
            "[INCIDENT] Incident processing finished."
        )

    # ======================================================
    # MJPEG STREAM
    # ======================================================

    def mjpeg_stream(self):

        while True:

            with self.lock:

                frame = (
                    None
                    if self.latest is None
                    else self.latest.copy()
                )

            if frame is None:

                time.sleep(0.05)

                continue

            ok, buffer = cv2.imencode(
                ".jpg",
                frame,
                [
                    cv2.IMWRITE_JPEG_QUALITY,
                    80
                ]
            )

            if ok:

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    +
                    buffer.tobytes()
                    +
                    b"\r\n"
                )

    # ======================================================
    # STATUS
    # ======================================================

    def status(self):

        return {

            "running":
                self.running,

            "camera_started":
                self.started,

            "error":
                self.error,

            "state":
                self.eventer.state,

            "event_confidence":
                self.eventer.last_event_conf,

            "last_incident":
                self.last_incident
        }