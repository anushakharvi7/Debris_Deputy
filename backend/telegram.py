import requests

from backend.config import settings
from backend.database import db


def _telegram_url(method):
    token = settings.get(
        "TELEGRAM_BOT_TOKEN"
    )

    return (
        f"https://api.telegram.org/"
        f"bot{token}/{method}"
    )


def send_incident(
    image_path,
    incident_id,
    message
):
    token = settings.get(
        "TELEGRAM_BOT_TOKEN"
    )

    chat_id = settings.get(
        "TELEGRAM_CHAT_ID"
    )

    if not token or not chat_id:
        return False, "Telegram not configured"

    url = _telegram_url(
        "sendPhoto"
    )

    keyboard = {
        "inline_keyboard": [
            [
                {
                    "text": "YES - garbage",
                    "callback_data": (
                        "YES:" + str(incident_id)
                    )
                },
                {
                    "text": "NO - not garbage",
                    "callback_data": (
                        "NO:" + str(incident_id)
                    )
                }
            ]
        ]
    }

    try:
        with open(
            image_path,
            "rb"
        ) as photo:

            response = requests.post(
                url,
                data={
                    "chat_id": chat_id,
                    "caption": message,
                    "reply_markup": __import__(
                        "json"
                    ).dumps(keyboard)
                },
                files={
                    "photo": photo
                },
                timeout=15
            )

        return (
            response.ok,
            response.text
        )

    except Exception as exc:
        return (
            False,
            str(exc)
        )


def answer_callback(
    callback_query_id,
    text
):
    if not settings.get(
        "TELEGRAM_BOT_TOKEN"
    ):
        return False

    try:
        response = requests.post(
            _telegram_url(
                "answerCallbackQuery"
            ),
            json={
                "callback_query_id":
                    callback_query_id,
                "text": text
            },
            timeout=10
        )

        return response.ok

    except Exception:
        return False


def edit_message_reply_markup(
    chat_id,
    message_id
):
    if not settings.get(
        "TELEGRAM_BOT_TOKEN"
    ):
        return False

    try:
        response = requests.post(
            _telegram_url(
                "editMessageReplyMarkup"
            ),
            json={
                "chat_id": chat_id,
                "message_id": message_id,
                "reply_markup": {
                    "inline_keyboard": []
                }
            },
            timeout=10
        )

        return response.ok

    except Exception:
        return False


# ============================================================
# NEW: EDIT TELEGRAM INCIDENT CAPTION
# ============================================================

def edit_message_caption(
    chat_id,
    message_id,
    caption
):
    """
    Update the original Telegram incident caption
    and remove the YES/NO buttons.
    """

    if not settings.get(
        "TELEGRAM_BOT_TOKEN"
    ):
        return False

    try:
        response = requests.post(
            _telegram_url(
                "editMessageCaption"
            ),
            json={
                "chat_id": chat_id,
                "message_id": message_id,
                "caption": caption,
                "reply_markup": {
                    "inline_keyboard": []
                }
            },
            timeout=10
        )

        return response.ok

    except Exception:
        return False


# ============================================================
# TELEGRAM CAPTION BUILDER
# ============================================================

def _build_updated_caption(
    incident,
    action
):
    area = incident.get(
        "area",
        settings.get("AREA_NAME")
    )

    waste_class = incident.get(
        "waste_class",
        "candidate"
    )

    confidence = incident.get(
        "event_confidence",
        0
    )

    created_at = incident.get(
        "created_at",
        ""
    )

    incident_id = incident.get(
        "_id",
        ""
    )

    if action == "YES":
        response_text = "YES - garbage"
        status_text = "CONFIRMED"
        status_icon = "✅"
    else:
        response_text = "NO - not garbage"
        status_text = "REJECTED"
        status_icon = "❌"

    try:
        confidence_text = f"{float(confidence):.2f}"
    except (
        TypeError,
        ValueError
    ):
        confidence_text = "0.00"

    return (
        "Debris Deputy Incident\n"
        f"Area: {area}\n"
        f"Object: {waste_class}\n"
        f"Event confidence: {confidence_text}\n"
        f"Time: {created_at}\n"
        f"Incident ID: {incident_id}\n\n"
        f"Status: {status_icon} {status_text}\n"
        f"Response: {response_text}"
    )


# ============================================================
# TELEGRAM WEBHOOK PROCESSING
# ============================================================

def process_update(update):
    """
    Process Telegram webhook updates.

    Expected callback_data:

        YES:<incident_id>
        NO:<incident_id>
    """

    callback = update.get(
        "callback_query"
    )

    if not callback:
        return {
            "handled": False,
            "reason": "No callback query"
        }

    callback_id = callback.get(
        "id"
    )

    data = str(
        callback.get(
            "data",
            ""
        )
    )

    if ":" not in data:
        answer_callback(
            callback_id,
            "Invalid feedback."
        )

        return {
            "handled": False,
            "reason": "Invalid callback data"
        }

    action, incident_id = data.split(
        ":",
        1
    )

    action = action.upper()

    if action not in {
        "YES",
        "NO"
    }:
        answer_callback(
            callback_id,
            "Invalid feedback."
        )

        return {
            "handled": False,
            "reason": "Invalid action"
        }

    # --------------------------------------------------------
    # Update MongoDB
    # --------------------------------------------------------

    success = db.apply_feedback(
        incident_id,
        action
    )

    if success:

        # ----------------------------------------------------
        # Tell Telegram user that the click was processed
        # ----------------------------------------------------

        if action == "YES":
            callback_message = (
                "Incident confirmed as garbage."
            )
        else:
            callback_message = (
                "Incident marked as not garbage."
            )

        answer_callback(
            callback_id,
            callback_message
        )

        # ----------------------------------------------------
        # Get updated incident from MongoDB
        # ----------------------------------------------------

        incident = db.get_incident(
            incident_id
        )

        message_data = callback.get(
            "message",
            {}
        )

        chat = message_data.get(
            "chat",
            {}
        )

        chat_id = chat.get(
            "id"
        )

        message_id = message_data.get(
            "message_id"
        )

        # ----------------------------------------------------
        # Update original Telegram message
        # ----------------------------------------------------

        telegram_updated = False

        if (
            chat_id is not None
            and message_id is not None
            and incident is not None
        ):

            updated_caption = (
                _build_updated_caption(
                    incident,
                    action
                )
            )

            telegram_updated = (
                edit_message_caption(
                    chat_id,
                    message_id,
                    updated_caption
                )
            )

            # ------------------------------------------------
            # Fallback:
            # If caption editing fails, at least remove
            # the YES/NO buttons as before.
            # ------------------------------------------------

            if not telegram_updated:

                telegram_updated = (
                    edit_message_reply_markup(
                        chat_id,
                        message_id
                    )
                )

        return {
            "handled": True,
            "incident_id": incident_id,
            "action": action,
            "updated": True,
            "telegram_updated": telegram_updated
        }

    # --------------------------------------------------------
    # MongoDB update failed
    # --------------------------------------------------------

    answer_callback(
        callback_id,
        "Incident could not be updated."
    )

    return {
        "handled": True,
        "incident_id": incident_id,
        "action": action,
        "updated": False
    }