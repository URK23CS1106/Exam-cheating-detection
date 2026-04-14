import os
import cv2
import json
import hashlib
import secrets
import datetime


def ensure_dir(directory):
    """Ensure directory exists."""
    if not os.path.exists(directory):
        os.makedirs(directory)


def save_json(path, data):
    """Save JSON data to a file."""
    ensure_dir(os.path.dirname(path) or ".")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_json(path, default=None):
    """Load JSON data from a file, returning default if missing."""
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return default


def hash_password(password, salt=None):
    """Hash a password with PBKDF2 and a random salt."""
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120000
    )
    return f"{salt}${digest.hex()}"


def verify_password(password, hashed_password):
    """Verify a plain password against a hashed value."""
    if not hashed_password or "$" not in hashed_password:
        return False
    salt, digest = hashed_password.split("$", 1)
    new_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120000
    ).hex()
    return secrets.compare_digest(new_digest, digest)


def capture_screenshot(frame, event_type, screenshots_dir="backend/logs/screenshots"):
    """
    Saves a screenshot of a suspicious event.
    Returns the path to the saved image.
    """
    ensure_dir(screenshots_dir)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{event_type}_{timestamp}.jpg"
    filepath = os.path.join(screenshots_dir, filename)
    
    # Add timestamp/event text on the frame for context
    annotated_frame = frame.copy()
    cv2.putText(annotated_frame, f"Event: {event_type} | {timestamp}", 
                (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    
    cv2.imwrite(filepath, annotated_frame)
    return filepath


def get_timestamp():
    """Returns formatted timestamp string."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
