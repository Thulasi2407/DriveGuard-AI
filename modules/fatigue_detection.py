
import numpy as np
import time
from collections import deque


# MediaPipe eye landmark indexes
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]


# Detection settings
EAR_THRESHOLD = 0.15
MAR_THRESHOLD = 0.50
CLOSED_TIME_LIMIT = 2.0
CALIBRATION_FRAMES = 60


class FatigueDetector:

    def __init__(self):

        self.eye_closed_start = None
        self.eye_history = deque()

        # Calibration variables
        self.open_eye_values = []
        self.calibrated = False
        self.open_eye_ear = None
        self.ear_threshold = EAR_THRESHOLD

    # Calculate distance between two points
    def distance(self, p1, p2):

        return np.linalg.norm(p1 - p2)

    # Calculate Eye Aspect Ratio
    def calculate_ear(self, points):

        A = self.distance(points[1], points[5])
        B = self.distance(points[2], points[4])
        C = self.distance(points[0], points[3])

        if C == 0:
            return 0

        return (A + B) / (2.0 * C)

    # Calculate Mouth Aspect Ratio
    def calculate_mar(self, face, w, h):

        top = np.array([
            face[13].x * w,
            face[13].y * h
        ])

        bottom = np.array([
            face[14].x * w,
            face[14].y * h
        ])

        left = np.array([
            face[78].x * w,
            face[78].y * h
        ])

        right = np.array([
            face[308].x * w,
            face[308].y * h
        ])

        vertical = self.distance(top, bottom)
        horizontal = self.distance(left, right)

        if horizontal == 0:
            return 0

        return vertical / horizontal

    # Process facial landmarks
    def process(self, face, w, h):

        current_time = time.monotonic()

        # Get left eye coordinates
        left_points = np.array([
            [face[i].x * w, face[i].y * h]
            for i in LEFT_EYE
        ])

        # Get right eye coordinates
        right_points = np.array([
            [face[i].x * w, face[i].y * h]
            for i in RIGHT_EYE
        ])

        # Calculate individual EAR
        left_ear = self.calculate_ear(left_points)
        right_ear = self.calculate_ear(right_points)

        # Calculate average EAR
        ear = (left_ear + right_ear) / 2.0

        # Calculate MAR
        mar = self.calculate_mar(face, w, h)

        # Calibrate using naturally open eyes
        if not self.calibrated:

            self.open_eye_values.append(ear)

            if len(self.open_eye_values) >= CALIBRATION_FRAMES:

                self.open_eye_ear = float(
                    np.median(self.open_eye_values)
                )

                self.ear_threshold = (
                    self.open_eye_ear * 0.70
                )

                self.calibrated = True

                print(
                    "Calibration completed!",
                    "Open EAR:",
                    round(self.open_eye_ear, 3),
                    "Threshold:",
                    round(self.ear_threshold, 3)
                )

        # Detect eye state
        if not self.calibrated:

            eyes_closed = False
            eye_state = "CALIBRATING"

        else:

            eyes_closed = ear < self.ear_threshold

            eye_state = (
                "CLOSED" if eyes_closed else "OPEN"
            )

        # Calculate eye closure duration
        if eyes_closed:

            if self.eye_closed_start is None:
                self.eye_closed_start = current_time

            closure_duration = (
                current_time - self.eye_closed_start
            )

        else:

            self.eye_closed_start = None
            closure_duration = 0

        # Store eye history
        self.eye_history.append(
            (current_time, eyes_closed)
        )

        # Keep latest 60 seconds
        while (
            self.eye_history
            and current_time - self.eye_history[0][0] > 60
        ):
            self.eye_history.popleft()

        # Calculate PERCLOS
        perclos = (
            sum(closed for _, closed in self.eye_history)
            / len(self.eye_history) * 100
            if self.eye_history else 0
        )

        # Fatigue classification
        if not self.calibrated:

            status = "CALIBRATING"

        elif closure_duration >= CLOSED_TIME_LIMIT:

            status = "CRITICAL"

        elif perclos >= 40:

            status = "DROWSY"

        elif mar >= MAR_THRESHOLD:

            status = "DROWSY"

        else:

            status = "NORMAL"

        return {
            "EAR": round(ear, 3),
            "LEFT_EAR": round(left_ear, 3),
            "RIGHT_EAR": round(right_ear, 3),
            "MAR": round(mar, 3),
            "closure_duration": round(closure_duration, 2),
            "PERCLOS": round(perclos, 2),
            "EAR_THRESHOLD": round(self.ear_threshold, 3),
            "CALIBRATED": self.calibrated,
            "EYE_STATE": eye_state,
            "status": status
        }
