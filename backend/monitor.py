import cv2
import threading
import time
import csv
import os
import json
from backend.detector import AIDetector
from backend.rule_engine import RuleEngine
from backend.utils import get_timestamp, capture_screenshot, ensure_dir

class AdvancedMonitoringSession:
    def __init__(self, log_file="backend/logs/logs.csv"):
        self.is_active = False
        self.thread = None
        self.cap = None
        self.log_file = log_file
        
        self.detector = AIDetector()
        self.engine = RuleEngine()
        self.current_frame = None # For live streaming
        self.frame_lock = threading.Lock() # Thread safety for frame access
        
        self.latest_result = {
            "status": "Stopped",
            "score": 0,
            "reason": "System Ready",
            "timestamp": get_timestamp(),
            "student_name": None,
            "secure_mode": False
        }
        
        # Admin verification cache (to simulate 'Accept'/'False Positive')
        self.admin_verifications = {} # {timestamp: "Validated" / "False Positive"}
        self.student_name = None
        self.secure_mode = False

        ensure_dir(os.path.dirname(self.log_file))
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Event", "Confidence", "Status", "Reason", "Admin_Action"])

    def start(self, student_name=None, secure_mode=False):
        if self.is_active:
            return False, "Already active."

        if not student_name:
            return False, "Student name is required to start monitoring."

        self.student_name = student_name
        self.secure_mode = secure_mode
        
        # Comprehensive Camera Discovery Logic
        # Try DSHOW first (most stable for OpenCV), then MSMF
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, None]
        indices = [0, 1] 
        
        found = False
        message = "Webcam unavailable."

        for backend in backends:
            for index in indices:
                try:
                    if backend is not None:
                        self.cap = cv2.VideoCapture(index, backend)
                    else:
                        self.cap = cv2.VideoCapture(index)
                    
                    if not self.cap.isOpened():
                        continue

                    # WARM-UP & VALIDATION PHASE
                    # Discard first few frames to allow sensor to calibrate
                    valid_frames = 0
                    for _ in range(10):
                        ret, test_frame = self.cap.read()
                        if ret and test_frame is not None:
                            # Use StdDev to detect 'Static' or 'Blank'
                            _, stddev = cv2.meanStdDev(test_frame)
                            if stddev.mean() > 5: # Basic check for content vs static/blank
                                valid_frames += 1
                    
                    if valid_frames >= 2: # At least some valid frames detected
                        found = True
                        break
                    else:
                        self.cap.release()
                except Exception as e:
                    print(f"Failed to init camera {index} with backend {backend}: {e}")
            if found: break
            
        if not found:
            return False, "Webcam producing noise or locked. Ensure other apps (Zoom/Teams) are closed."
        
        # Set resolution for stability
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self.is_active = True
        self.engine.reset() 
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return True, "Advanced Monitoring Online (Stable)."

    def stop(self):
        if not self.is_active:
            return False, "Not active."
        
        self.is_active = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()
        
        self.latest_result["status"] = "Stopped"
        self.latest_result["reason"] = "Session Terminated"
        self.latest_result["student_name"] = None
        self.latest_result["secure_mode"] = False
        self.student_name = None
        self.secure_mode = False
        return True, "Monitoring Suspended."

    def _run(self):
        while self.is_active:
            ret, frame = self.cap.read()
            if not ret: 
                self.latest_result["reason"] = "Error: Webcam frame read failure"
                self.latest_result["status"] = "Suspicious" # Alert admin
                break
            
            # Analyze frame
            raw_metrics = self.detector.analyse_frame(frame)
            
            # Process via Rule Engine (Verification Logic)
            verdict = self.engine.get_final_verdict(raw_metrics["events"])
            
            # --- Annotate Frame for Streaming ---
            annotated = frame.copy()
            for (x, y, w, h) in raw_metrics.get("boxes", []):
                color = (16, 185, 129) if verdict["status"] == "Normal" else (239, 68, 68)
                cv2.rectangle(annotated, (x, y), (x+w, y+h), color, 2)
            
            # Add text overlay
            label = f"{verdict['status']} | Confidence: {int(verdict['score']*100)}%"
            cv2.putText(annotated, label, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            with self.frame_lock:
                self.current_frame = annotated
            
            # Update state
            self.latest_result = {
                "status": verdict["status"],
                "score": verdict["score"],
                "reason": verdict["reason"],
                "timestamp": get_timestamp(),
                "face_count": raw_metrics["face_count"]
            }
            
            # Log significant events
            if verdict["status"] != "Normal":
                self._log_event(verdict)
                
                # Capture screenshot for 'Cheating' events
                if verdict["status"] == "Cheating":
                    capture_screenshot(frame, verdict["status"])
            
            time.sleep(0.5) # Balanced frequency for stability

    def _log_event(self, verdict):
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                get_timestamp(),
                verdict["reason"].split("(")[0].strip(), # Basic event type
                f"{int(verdict['score']*100)}%",
                verdict["status"],
                verdict["reason"],
                "Pending" # Initial admin action
            ])

    def record_admin_action(self, timestamp, action):
        """Mock persistence for Admin verification."""
        self.admin_verifications[timestamp] = action
        return True

    def get_logs(self, limit=50):
        if not os.path.exists(self.log_file): return []
        try:
            import pandas as pd
            df = pd.read_csv(self.log_file)
            # Merge with in-memory admin actions if they exist
            # (In a real app, we'd update the CSV directly or use a DB)
            logs = df.tail(limit).to_dict('records')
            for log in logs:
                t = log.get("Timestamp")
                if t in self.admin_verifications:
                    log["Admin_Action"] = self.admin_verifications[t]
            return logs[::-1]
        except:
            return []

    def get_status(self):
        self.latest_result["student_name"] = self.student_name
        self.latest_result["secure_mode"] = self.secure_mode
        return {
            "active": self.is_active,
            "latest": self.latest_result
        }

    def record_external_event(self, event_type, reason):
        """Record an event triggered by the frontend (e.g. Tab Switch)."""
        verdict = {
            "reason": reason,
            "status": "Suspicious",
            "score": 0.5
        }
        self._log_event(verdict)
        return True

    def get_frame(self):
        """Returns the latest annotated frame as a JPEG encoding."""
        with self.frame_lock:
            if self.current_frame is None:
                return None
            ret, buffer = cv2.imencode('.jpg', self.current_frame)
            return buffer.tobytes() if ret else None
