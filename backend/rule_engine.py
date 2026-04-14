"""
rule_engine.py — Confidence & Verification Logic
==============================================
Implements:
  - Event weighting (Confidence setup)
  - Temporal verification (Event persistence)
  - Final verdict classification
"""

class RuleEngine:
    def __init__(self):
        # Confidence config
        self.weights = {
            "LOOKING_AWAY": 0.4,
            "HEAD_TURNED": 0.3,
            "MULTIPLE_FACES": 0.8,
            "NO_FACE": 0.6,
            "HAND_GESTURE": 0.4,
            "HAND_RAISE": 0.55
        }
        
        # Event history for temporal verification (last N frames)
        self.history = []
        self.history_size = 15 # approx 5-8 seconds at low processing rate
        
        # Thresholds for final verdict
        self.suspicious_threshold = 0.5
        self.cheating_threshold = 0.8

    def process_frame_events(self, active_events):
        """
        Calculates confidence score for a single frame.
        """
        if not active_events:
            return 0, "Normal"
            
        # Cumulative score capped at 1.0 (but we can use max if we prefer)
        # Using Max + small additive logic for multi-fail
        base_score = 0
        reasons = []
        
        for event in active_events:
            weight = self.weights.get(event, 0)
            base_score = max(base_score, weight)
            reasons.append(event.replace("_", " ").title())
            
        return base_score, ", ".join(reasons)

    def get_final_verdict(self, current_events):
        """
        Updates history and returns a verified decision.
        Logic: Only escalate to 'Cheating' if suspicious behavior persists.
        """
        frame_score, reason = self.process_frame_events(current_events)
        self.history.append(frame_score)
        if len(self.history) > self.history_size:
            self.history.pop(0)
            
        # Average score over history (temporal verification)
        avg_score = sum(self.history) / len(self.history)
        
        # Boosting: If multiple faces are detected, escalate faster
        is_multiple = "MULTIPLE_FACES" in current_events
        
        status = "Normal"
        if avg_score >= self.cheating_threshold or (is_multiple and avg_score > 0.4):
            status = "Cheating"
        elif avg_score >= self.suspicious_threshold or frame_score > 0.5:
            status = "Suspicious"
            
        # Explainable message
        if status == "Normal":
            message = "Student is attentive"
        else:
            message = f"{reason} detected ({int(avg_score*100)}% verified confidence)"
            
        return {
            "status": status,
            "score": avg_score,
            "reason": message
        }

    def reset(self):
        self.history = []
