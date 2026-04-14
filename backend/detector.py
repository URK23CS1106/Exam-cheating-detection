"""
detector.py — Robust OpenCV Detection Module (Multi-Pass)
======================================================
Updated with dual-cascade pass and tuned parameters for 
better sensitivity in varied lighting and head poses.
"""

import cv2
import os
import numpy as np

try:
    import mediapipe as mp
    HAS_MEDIAPIPE = True
except ImportError:
    mp = None
    HAS_MEDIAPIPE = False

class AIDetector:
    def __init__(self):
        # Using Haar Cascades for maximum compatibility
        CASCADE_DIR = cv2.data.haarcascades
        
        # Load multiple cascades for multi-pass detection
        self.face_cascade_default = cv2.CascadeClassifier(os.path.join(CASCADE_DIR, "haarcascade_frontalface_default.xml"))
        self.face_cascade_alt = cv2.CascadeClassifier(os.path.join(CASCADE_DIR, "haarcascade_frontalface_alt.xml"))
        self.eye_cascade = cv2.CascadeClassifier(os.path.join(CASCADE_DIR, "haarcascade_eye.xml"))
        
        self.holistic = None
        if HAS_MEDIAPIPE:
            self.holistic = mp.solutions.holistic.Holistic(
                static_image_mode=False,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.mp = mp

    def analyse_frame(self, frame):
        """
        Processes frame and returns metrics.
        Uses a two-pass face detection for improved reliability.
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray) # Improve contrast
        img_h, img_w = gray.shape

        # --- Pass 1: Global Frontal Default ---
        # Highly sensitive scaleFactor (1.1) to catch faces of all sizes
        faces = self.face_cascade_default.detectMultiScale(gray, 1.1, 4, minSize=(60, 60))
        
        # --- Pass 2: Backup Cascade (Alt) ---
        # If Pass 1 fails, try the alternative model which is often more accurate
        if len(faces) == 0:
            faces = self.face_cascade_alt.detectMultiScale(gray, 1.1, 3, minSize=(60, 60))

        output = {
            "face_count": len(faces),
            "gaze": "unknown",
            "head_pose": "unknown",
            "events": [],
            "boxes": [tuple(f) for f in faces] # Return boxes for drawing
        }

        if output["face_count"] == 0:
            output["events"].append("NO_FACE")
            return output

        if output["face_count"] > 1:
            output["events"].append("MULTIPLE_FACES")

        # Optional MediaPipe pose and hand detection
        if self.holistic is not None:
            try:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.holistic.process(rgb)

                if results.pose_landmarks:
                    output["pose"] = "detected"

                if results.left_hand_landmarks or results.right_hand_landmarks:
                    output["hands"] = "present"
                    output["events"].append("HAND_GESTURE")

                    if results.pose_landmarks:
                        nose_y = results.pose_landmarks.landmark[self.mp.solutions.holistic.PoseLandmark.NOSE].y
                        if results.left_hand_landmarks:
                            left_wrist_y = results.left_hand_landmarks.landmark[self.mp.solutions.hands.HandLandmark.WRIST].y
                            if left_wrist_y < nose_y:
                                output["events"].append("HAND_RAISE")
                        if results.right_hand_landmarks:
                            right_wrist_y = results.right_hand_landmarks.landmark[self.mp.solutions.hands.HandLandmark.WRIST].y
                            if right_wrist_y < nose_y:
                                output["events"].append("HAND_RAISE")
            except Exception:
                pass

        # Focus on the largest face
        faces = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)
        (x, y, w, h) = faces[0]
        
        # Region of Interest for interior face analysis
        roi_gray = gray[y : y + h, x : x + w]
        
        # 1. Gaze Logic (Iris/Eye Detection)
        # Using tree_eyeglasses or standard eyes
        eyes = self.eye_cascade.detectMultiScale(roi_gray, 1.05, 5, minSize=(20, 20))
        
        if len(eyes) < 1:
            output["gaze"] = "away"
            output["events"].append("LOOKING_AWAY")
        else:
            output["gaze"] = "center"

        # 2. Head Pose Logic (Position in Frame)
        face_center_x = x + w // 2
        frame_center_x = img_w // 2
        offset_x = (face_center_x - frame_center_x) / (img_w / 2)

        # Slightly relaxed thresholds for better user experience
        if offset_x < -0.35:
            output["head_pose"] = "left"
            output["events"].append("HEAD_TURNED")
        elif offset_x > 0.35:
            output["head_pose"] = "right"
            output["events"].append("HEAD_TURNED")
        else:
            output["head_pose"] = "center"

        return output
