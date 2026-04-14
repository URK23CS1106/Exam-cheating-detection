from functools import wraps
from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS
import os
import secrets

# CRITICAL: Disable HW transforms to fix static/noise issues on Windows
os.environ["OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS"] = "0"

from backend.monitor import AdvancedMonitoringSession
from backend.utils import (
    get_timestamp,
    capture_screenshot,
    ensure_dir,
    load_json,
    save_json,
    hash_password,
    verify_password,
)

app = Flask(__name__, static_folder="../frontend")
CORS(app)

USERS_FILE = "backend/users.json"
LOGIN_HISTORY_FILE = "backend/login_history.json"
SESSION_TOKENS = {}

# Ensure credential files exist
ensure_dir(os.path.dirname(USERS_FILE) or ".")
ensure_dir(os.path.dirname(LOGIN_HISTORY_FILE) or ".")
if not os.path.exists(USERS_FILE):
    save_json(USERS_FILE, {})
if not os.path.exists(LOGIN_HISTORY_FILE):
    save_json(LOGIN_HISTORY_FILE, [])

session = AdvancedMonitoringSession()


def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
        if not token:
            token = request.args.get("token", "")
        if token not in SESSION_TOKENS:
            return jsonify({"success": False, "message": "Unauthorized"}), 401
        return func(*args, **kwargs)
    return wrapper


def load_users():
    return load_json(USERS_FILE, {}) or {}


def save_users(users):
    save_json(USERS_FILE, users)


def record_login_history(username, password_hash, success):
    history = load_json(LOGIN_HISTORY_FILE, []) or []
    history.append({
        "timestamp": get_timestamp(),
        "username": username,
        "password_hash": password_hash,
        "success": success
    })
    save_json(LOGIN_HISTORY_FILE, history)


@app.route("/api/register", methods=["POST"])
def register():
    data = request.json or {}
    username = (data.get("username") or "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    users = load_users()
    if username in users:
        return jsonify({"success": False, "message": "Username already exists."}), 409

    users[username] = {
        "password_hash": hash_password(password),
        "created_at": get_timestamp()
    }
    save_users(users)
    return jsonify({"success": True, "message": "Account created successfully."})


@app.route("/api/login", methods=["POST"])
def login():
    data = request.json or {}
    username = (data.get("username") or "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required."}), 400

    users = load_users()
    user = users.get(username)
    if not user or not verify_password(password, user.get("password_hash", "")):
        record_login_history(username, "", False)
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    token = secrets.token_urlsafe(32)
    SESSION_TOKENS[token] = username
    record_login_history(username, user["password_hash"], True)
    return jsonify({"success": True, "token": token})


# --- Serve Dashboard ---

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/css/<path:path>")
def send_css(path):
    return send_from_directory(os.path.join(app.static_folder, "css"), path)

@app.route("/js/<path:path>")
def send_js(path):
    return send_from_directory(os.path.join(app.static_folder, "js"), path)

# --- APIs ---

@app.route("/api/start", methods=["POST"])
@require_auth
def start():
    data = request.json or {}
    student_name = (data.get("student_name") or "").strip()
    secure_mode = bool(data.get("secure_mode", False))
    success, message = session.start(student_name=student_name, secure_mode=secure_mode)
    return jsonify({"success": success, "message": message})

@app.route("/api/login_history", methods=["GET"])
@require_auth
def login_history():
    history = load_json(LOGIN_HISTORY_FILE, []) or []
    return jsonify(history[-20:])

@app.route("/api/stop", methods=["POST"])
@require_auth
def stop():
    success, message = session.stop()
    return jsonify({"success": success, "message": message})

@app.route("/api/status", methods=["GET"])
@require_auth
def get_status():
    return jsonify(session.get_status())

@app.route("/api/logs", methods=["GET"])
@require_auth
def get_logs():
    limit = request.args.get("limit", default=30, type=int)
    return jsonify(session.get_logs(limit=limit))

def generate_video_stream():
    """Generator for MJPEG stream."""
    while True:
        frame_bytes = session.get_frame()
        if frame_bytes:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        import time
        time.sleep(0.1) # 10 FPS stream for smoothness/efficiency

@app.route("/api/video_feed")
@require_auth
def video_feed():
    return Response(generate_video_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/api/verify", methods=["POST"])
@require_auth
def verify_event():
    """Admin action: Accept Cheating or False Positive."""
    data = request.json
    timestamp = data.get("timestamp")
    action = data.get("action")
    if timestamp and action:
        session.record_admin_action(timestamp, action)
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Missing data"}), 400

@app.route("/api/record_event", methods=["POST"])
@require_auth
def record_event():
    """Record an external security event (e.g. Tab Switch)."""
    data = request.json
    event_type = data.get("type")
    reason = data.get("reason")
    if event_type and reason:
        session.record_external_event(event_type, reason)
        return jsonify({"success": True})
    return jsonify({"success": False}), 400

if __name__ == "__main__":
    os.makedirs("backend/logs", exist_ok=True)
    os.makedirs("backend/logs/screenshots", exist_ok=True)
    
    print("Advanced AI Exam Proctoring System")
    print("----------------------------------")
    print("Backend online: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
