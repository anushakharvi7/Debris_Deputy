from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError
from imagehash import phash
from PIL import Image
from werkzeug.security import generate_password_hash

from backend.config import settings


class Database:
    def __init__(self):
        self.client = MongoClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=2000
        )

        self.db = self.client[settings.MONGO_DB]

        self.incidents = self.db.incidents
        self.municipal_authorities = self.db.municipal_authorities

        self._ensure_indexes()

    def _ensure_indexes(self):
        try:
            self.incidents.create_index(
                [
                    ("created_at", ASCENDING)
                ],
                expireAfterSeconds=settings.RETENTION_HOURS * 3600
            )

            self.incidents.create_index(
                [
                    ("status", ASCENDING),
                    ("created_at", DESCENDING)
                ]
            )

            self.municipal_authorities.create_index(
                [("email", ASCENDING)],
                unique=True
            )

        except Exception:
            pass

    def available(self):
        try:
            self.client.admin.command("ping")
            return True
        except Exception:
            return False

    def duplicate(self, image_path):
        try:
            new_hash = phash(Image.open(image_path))

            cutoff = (
                datetime.now(timezone.utc)
                - timedelta(
                    seconds=settings.DUPLICATE_WINDOW_SECONDS
                )
            )

            for doc in self.incidents.find(
                {
                    "created_at": {
                        "$gte": cutoff
                    }
                },
                {
                    "image_hash": 1
                }
            ):
                old = doc.get("image_hash")

                if old:
                    if (
                        new_hash
                        - type(new_hash)(old)
                        <= settings.DUPLICATE_HASH_DISTANCE
                    ):
                        return True

        except Exception:
            return False

        return False

    def create_incident(self, data):
        data = dict(data)

        data.setdefault(
            "_id",
            str(uuid.uuid4())
        )

        data.setdefault(
            "created_at",
            datetime.now(timezone.utc)
        )

        data.setdefault(
            "status",
            "PENDING"
        )

        try:
            self.incidents.insert_one(data)
            return data["_id"]

        except PyMongoError as exc:
            print(
                f"[DATABASE] create_incident failed: {exc}"
            )
            return None

    def list_incidents(self, limit=100):
        try:
            docs = list(
                self.incidents
                .find()
                .sort("created_at", DESCENDING)
                .limit(limit)
            )

            for doc in docs:
                doc["_id"] = str(doc["_id"])

                if isinstance(
                    doc.get("created_at"),
                    datetime
                ):
                    doc["created_at"] = (
                        doc["created_at"].isoformat()
                    )

            return docs

        except Exception:
            return []

    def get_incident(self, incident_id):
        try:
            doc = self.incidents.find_one(
                {"_id": incident_id}
            )

            if not doc:
                return None

            doc["_id"] = str(doc["_id"])

            if isinstance(
                doc.get("created_at"),
                datetime
            ):
                doc["created_at"] = (
                    doc["created_at"].isoformat()
                )

            if isinstance(
                doc.get("feedback_at"),
                datetime
            ):
                doc["feedback_at"] = (
                    doc["feedback_at"].isoformat()
                )

            return doc

        except Exception:
            return None

    def stats(self):
        try:
            return {
                "total": self.incidents.count_documents({}),
                "pending": self.incidents.count_documents(
                    {"status": "PENDING"}
                ),
                "confirmed": self.incidents.count_documents(
                    {"status": "CONFIRMED"}
                ),
                "cleaned": self.incidents.count_documents(
                    {"status": "CLEANED"}
                ),
                "rejected": self.incidents.count_documents(
                    {"status": "REJECTED"}
                ),
            }

        except Exception:
            return {
                "total": 0,
                "pending": 0,
                "confirmed": 0,
                "cleaned": 0,
                "rejected": 0
            }

    def apply_feedback(self, incident_id, action):
        status = (
            "CONFIRMED"
            if action == "YES"
            else "REJECTED"
        )

        try:
            result = self.incidents.update_one(
                {"_id": incident_id},
                {
                    "$set": {
                        "status": status,
                        "feedback_at": datetime.now(
                            timezone.utc
                        )
                    }
                }
            )

            return result.matched_count > 0

        except Exception:
            return False

    def register_authority(
        self,
        authority_name,
        officer_name,
        email,
        phone,
        municipality,
        password
    ):
        authority_name = authority_name.strip()
        officer_name = officer_name.strip()
        email = email.strip().lower()
        phone = phone.strip()
        municipality = municipality.strip()

        if not all(
            [
                authority_name,
                officer_name,
                email,
                phone,
                municipality,
                password
            ]
        ):
            return {
                "ok": False,
                "error": "All fields are required."
            }

        try:
            existing = self.municipal_authorities.find_one(
                {"email": email}
            )

            if existing:
                return {
                    "ok": False,
                    "error": "An authority account with this email already exists."
                }

            authority_id = str(uuid.uuid4())

            document = {
                "_id": authority_id,
                "authority_name": authority_name,
                "officer_name": officer_name,
                "email": email,
                "phone": phone,
                "municipality": municipality,
                "password_hash": generate_password_hash(
                    password
                ),
                "created_at": datetime.now(
                    timezone.utc
                ),
                "status": "REGISTERED"
            }

            self.municipal_authorities.insert_one(
                document
            )

            return {
                "ok": True,
                "authority_id": authority_id
            }

        except PyMongoError as exc:
            return {
                "ok": False,
                "error": str(exc)
            }

    def list_authorities(self, limit=50):
        try:
            docs = list(
                self.municipal_authorities
                .find(
                    {},
                    {
                        "password_hash": 0
                    }
                )
                .sort(
                    "created_at",
                    DESCENDING
                )
                .limit(limit)
            )

            for doc in docs:
                doc["_id"] = str(doc["_id"])

                if isinstance(
                    doc.get("created_at"),
                    datetime
                ):
                    doc["created_at"] = (
                        doc["created_at"].isoformat()
                    )

            return docs

        except Exception:
            return []


db = Database()