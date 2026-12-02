from app import app, start_background
from backend.scheduler import start_scheduler
if __name__ == "__main__":
    start_scheduler()
    start_background()
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
