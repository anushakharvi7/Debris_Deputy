import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _bool(name, default=True):
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes", "on")


class Settings:
    CAMERA_SOURCE = os.getenv("CAMERA_SOURCE", "0")
    CAMERA_ID = os.getenv("CAMERA_ID", "CAM-001")
    AREA_NAME = os.getenv("AREA_NAME", "Area 1")

    MODEL_PATH = os.getenv("MODEL_PATH", "models/yolov8n.pt")
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.35"))
    IOU_THRESHOLD = float(os.getenv("IOU_THRESHOLD", "0.45"))

    EVENT_CONFIDENCE_THRESHOLD = float(
        os.getenv("EVENT_CONFIDENCE_THRESHOLD", "0.70")
    )

    GROUND_ZONE_RATIO = float(
        os.getenv("GROUND_ZONE_RATIO", "0.70")
    )

    STATIONARY_FRAMES = int(
        os.getenv("STATIONARY_FRAMES", "10")
    )

    STATIONARY_DISTANCE_THRESHOLD = float(
        os.getenv("STATIONARY_DISTANCE_THRESHOLD", "40")
    )

    DUPLICATE_HASH_DISTANCE = int(
        os.getenv("DUPLICATE_HASH_DISTANCE", "8")
    )

    DUPLICATE_WINDOW_SECONDS = int(
        os.getenv("DUPLICATE_WINDOW_SECONDS", "300")
    )

    FOLLOWUP_HOURS = float(
        os.getenv("FOLLOWUP_HOURS", "6")
    )

    RETENTION_HOURS = int(
        os.getenv("RETENTION_HOURS", "48")
    )

    DND_ENABLED = _bool("DND_ENABLED", False)

    DND_START = os.getenv("DND_START", "19:00")
    DND_END = os.getenv("DND_END", "10:00")

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

    MONGO_URI = os.getenv(
        "MONGO_URI",
        "mongodb://localhost:27017"
    )

    MONGO_DB = os.getenv(
        "MONGO_DB",
        "DebrisDeputy"
    )

    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))

    DEBUG_OVERLAY = _bool("DEBUG_OVERLAY", True)

    def __init__(self):
        self._runtime = {}

    def update_runtime(self, data):
        for key in (
            "AREA_NAME",
            "DND_ENABLED",
            "DND_START",
            "DND_END",
        ):
            if key in data:
                value = data[key]

                if key == "DND_ENABLED":
                    if isinstance(value, bool):
                        self._runtime[key] = value
                    else:
                        self._runtime[key] = str(value).lower() in (
                            "1",
                            "true",
                            "yes",
                            "on",
                        )
                else:
                    self._runtime[key] = str(value)

    def get(self, key):
        return self._runtime.get(
            key,
            getattr(self, key)
        )

    def public_dict(self):
        return {
            "CAMERA_ID": self.get("CAMERA_ID"),
            "AREA_NAME": self.get("AREA_NAME"),
            "DND_ENABLED": self.get("DND_ENABLED"),
            "DND_START": self.get("DND_START"),
            "DND_END": self.get("DND_END"),
            "FOLLOWUP_HOURS": self.get("FOLLOWUP_HOURS"),
            "RETENTION_HOURS": self.get("RETENTION_HOURS"),
            "EVENT_CONFIDENCE_THRESHOLD": self.get(
                "EVENT_CONFIDENCE_THRESHOLD"
            ),
            "TELEGRAM_CONFIGURED": bool(
                self.get("TELEGRAM_BOT_TOKEN")
                and self.get("TELEGRAM_CHAT_ID")
            ),
        }


settings = Settings()