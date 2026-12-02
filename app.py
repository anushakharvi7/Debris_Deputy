import threading
from pathlib import Path

from flask import (
    Flask,
    render_template,
    Response,
    jsonify,
    request,
    send_from_directory
)
from flask_cors import CORS

from backend.config import settings
from backend.database import db
from backend.telegram import process_update
from ai.camera import SurveillanceEngine


ROOT = Path(__file__).resolve().parent
SNAPSHOT_DIR = ROOT / "snapshots"
SNAPSHOT_DIR.mkdir(exist_ok=True)


app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

CORS(app)

engine = SurveillanceEngine()


# ============================================================
# PAGES
# ============================================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/live")
def live():
    return render_template("live.html")


@app.route("/records")
def records():
    return render_template("records.html")


@app.route("/notifications")
def notifications():
    return render_template("notifications.html")


@app.route("/authority")
def authority():
    return render_template("authority.html")


@app.route("/settings")
def settings_page():
    return render_template("settings.html")


# ============================================================
# CAMERA STREAM
# ============================================================

@app.route("/video_feed")
def video_feed():
    return Response(
        engine.mjpeg_stream(),
        mimetype="multipart/x-mixed-replace;boundary=frame"
    )


# ============================================================
# SNAPSHOT FILES
# ============================================================

@app.route("/snapshots/<path:filename>")
def snapshot(filename):
    return send_from_directory(
        str(SNAPSHOT_DIR),
        filename
    )


# ============================================================
# SYSTEM STATUS
# ============================================================

@app.route("/api/status")
def status():
    return jsonify(engine.status())


# ============================================================
# INCIDENTS
# ============================================================

@app.route("/api/incidents")
def incidents():
    try:
        limit = min(
            int(request.args.get("limit", 100)),
            500
        )
    except ValueError:
        limit = 100

    return jsonify(
        db.list_incidents(limit)
    )


@app.route("/api/incidents/<incident_id>")
def incident_detail(incident_id):
    incident = db.get_incident(incident_id)

    if not incident:
        return jsonify({
            "error": "Incident not found"
        }), 404

    return jsonify(incident)


@app.route("/api/incidents/<incident_id>/feedback", methods=["POST"])
def feedback(incident_id):
    data = request.get_json(silent=True) or {}

    action = str(
        data.get("action", "")
    ).upper()

    if action not in {"YES", "NO"}:
        return jsonify({
            "error": "action must be YES or NO"
        }), 400

    ok = db.apply_feedback(
        incident_id,
        action
    )

    return jsonify({
        "ok": ok
    })


# ============================================================
# STATISTICS
# ============================================================

@app.route("/api/stats")
def stats():
    return jsonify(
        db.stats()
    )


# ============================================================
# NOTIFICATIONS
# ============================================================

@app.route("/api/notifications")
def notification_list():
    try:
        limit = min(
            int(request.args.get("limit", 50)),
            200
        )
    except ValueError:
        limit = 50

    incidents_data = db.list_incidents(limit)

    notifications_data = []

    for incident in incidents_data:
        notifications_data.append({
            "id": incident.get("_id"),
            "type": "DISPOSAL_INCIDENT",
            "title": "Suspected disposal detected",
            "area": incident.get(
                "area",
                settings.get("AREA_NAME")
            ),
            "waste": incident.get(
                "waste_class",
                "candidate"
            ),
            "confidence": incident.get(
                "event_confidence",
                0
            ),
            "status": incident.get(
                "status",
                "PENDING"
            ),
            "created_at": incident.get(
                "created_at"
            ),
            "image_path": incident.get(
                "image_path"
            )
        })

    return jsonify(
        notifications_data
    )


# ============================================================
# SETTINGS
# ============================================================

@app.route("/api/settings", methods=["GET", "POST"])
def settings_api():

    if request.method == "POST":
        data = request.get_json(
            silent=True
        ) or {}

        settings.update_runtime(data)

    return jsonify(
        settings.public_dict()
    )


# ============================================================
# MUNICIPAL AUTHORITY REGISTRATION
# ============================================================

@app.route("/api/authority/register", methods=["POST"])
def authority_register():

    data = request.get_json(
        silent=True
    ) or {}

    result = db.register_authority(
        authority_name=data.get(
            "authority_name",
            ""
        ),
        officer_name=data.get(
            "officer_name",
            ""
        ),
        email=data.get(
            "email",
            ""
        ),
        phone=data.get(
            "phone",
            ""
        ),
        municipality=data.get(
            "municipality",
            ""
        ),
        password=data.get(
            "password",
            ""
        )
    )

    status_code = 201 if result.get(
        "ok"
    ) else 400

    return jsonify(result), status_code


@app.route("/api/authority/list")
def authority_list():

    return jsonify(
        db.list_authorities()
    )


# ============================================================
# TELEGRAM WEBHOOK
# ============================================================

@app.route("/api/telegram/webhook", methods=["POST"])
def telegram_webhook():

    update = request.get_json(
        silent=True
    ) or {}

    result = process_update(
        update
    )

    return jsonify({
        "ok": True,
        "result": result
    })


# ============================================================
# BACKGROUND CAMERA
# ============================================================

def start_background():
    engine.start()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    threading.Thread(
        target=start_background,
        daemon=True
    ).start()

    app.run(
        host=settings.HOST,
        port=settings.PORT,
        debug=False,
        threaded=True
    )