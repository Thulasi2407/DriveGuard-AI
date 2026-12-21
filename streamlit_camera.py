import cv2
import mediapipe as mp
import time
import av
import winsound
import wave
import math
import struct

from pathlib import Path
from streamlit_webrtc import VideoProcessorBase

from modules.fatigue_detection import FatigueDetector
from modules.incident_logger import IncidentLogger
from modules.alert_bridge import publish_passenger_alert


# =====================================================
# PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "face_landmarker.task"
SOUND_DIR = BASE_DIR / "sounds"

DROWSY_SOUND = SOUND_DIR / "drowsy.wav"
CRITICAL_SOUND = SOUND_DIR / "critical.wav"

# Limit inference resolution to reduce CPU workload.
MAX_PROCESS_WIDTH = 640

# Incident logging interval.
INCIDENT_LOG_INTERVAL = 1.0

cv2.setNumThreads(2)


# =====================================================
# DATABASE TEST IDs
# =====================================================

SESSION_ID = "STREAMLIT-SESSION-001"
TRIP_ID = 1
BUS_ID = 1
ROUTE_ID = 1
DRIVER_ID = 1


# =====================================================
# CREATE DRIVER ALARM SOUND FILES
# =====================================================

def create_sound_file(path, tones):

    SOUND_DIR.mkdir(exist_ok=True)

    if path.exists():
        return

    sample_rate = 22050

    with wave.open(str(path), "wb") as audio:

        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)

        frames = bytearray()

        for frequency, duration in tones:

            total_samples = int(sample_rate * duration)

            for i in range(total_samples):

                if frequency == 0:
                    sample = 0
                else:
                    sample = int(
                        12000 * math.sin(
                            2 * math.pi * frequency * i / sample_rate
                        )
                    )

                frames.extend(struct.pack("<h", sample))

        audio.writeframes(frames)


# =====================================================
# DRIVEGUARD VIDEO PROCESSOR
# =====================================================

class DriveGuardVideoProcessor(VideoProcessorBase):

    def __init__(self):

        self.detector = FatigueDetector()
        self.logger = IncidentLogger(cooldown=30)

        self.last_timestamp = 0
        self.last_incident_log_time = 0

        # DRIVER ALARM
        self.alarm_mode = None
        self.last_drowsy_beep = 0

        # PASSENGER ALERT
        # An alert is sent only when status changes INTO CRITICAL.
        self.last_passenger_status = "NORMAL"

        # CREATE SOUNDS ONLY IF REQUIRED
        create_sound_file(
            DROWSY_SOUND,
            [(850, 0.20)]
        )

        create_sound_file(
            CRITICAL_SOUND,
            [
                (1200, 0.25),
                (0, 0.12),
                (900, 0.25),
                (0, 0.12)
            ]
        )

        # MEDIAPIPE INITIALIZATION
        BaseOptions = mp.tasks.BaseOptions
        FaceLandmarker = mp.tasks.vision.FaceLandmarker
        FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
        RunningMode = mp.tasks.vision.RunningMode

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=str(MODEL_PATH)
            ),
            running_mode=RunningMode.VIDEO,
            num_faces=1
        )

        self.face_landmarker = FaceLandmarker.create_from_options(
            options
        )

        print("DriveGuard camera processor initialized.")

    # =================================================
    # DRIVER ALARM
    # =================================================

    def update_alarm(self, status):

        current_time = time.monotonic()

        try:

            if status == "CRITICAL":

                if self.alarm_mode != "CRITICAL":

                    winsound.PlaySound(
                        None,
                        winsound.SND_PURGE
                    )

                    winsound.PlaySound(
                        str(CRITICAL_SOUND),
                        winsound.SND_FILENAME |
                        winsound.SND_ASYNC |
                        winsound.SND_LOOP
                    )

                    self.alarm_mode = "CRITICAL"

                    print("CRITICAL DRIVER ALARM ACTIVATED")

            elif status == "DROWSY":

                if self.alarm_mode == "CRITICAL":

                    winsound.PlaySound(
                        None,
                        winsound.SND_PURGE
                    )

                if (
                    self.alarm_mode != "DROWSY"
                    or current_time - self.last_drowsy_beep >= 3
                ):

                    winsound.PlaySound(
                        str(DROWSY_SOUND),
                        winsound.SND_FILENAME |
                        winsound.SND_ASYNC
                    )

                    self.last_drowsy_beep = current_time
                    self.alarm_mode = "DROWSY"

            else:

                if self.alarm_mode is not None:

                    winsound.PlaySound(
                        None,
                        winsound.SND_PURGE
                    )

                    self.alarm_mode = None

                    print("DRIVER ALARM STOPPED")

        except Exception as error:

            print("Driver alarm error:", error)

    # =================================================
    # CRITICAL-ONLY PASSENGER ALERT
    # =================================================

    def update_passenger_alert(self, status):

        try:

            # Publish once when the status first becomes CRITICAL.
            # Do not publish again while CRITICAL continues.
            if (
                status == "CRITICAL"
                and self.last_passenger_status != "CRITICAL"
            ):

                publish_passenger_alert("CRITICAL")

                print("CRITICAL PASSENGER ALERT SENT")

            # Any non-critical status resets the transition detector.
            # A later CRITICAL state can therefore publish a new alert.
            self.last_passenger_status = status

        except Exception as error:

            print("Passenger alert error:", error)

    # =================================================
    # INCIDENT LOGGING
    # =================================================

    def log_incident(self, status, data):

        current_time = time.monotonic()

        if (
            current_time - self.last_incident_log_time
            < INCIDENT_LOG_INTERVAL
        ):
            return

        self.last_incident_log_time = current_time

        try:

            self.logger.log_incident(
                status,
                SESSION_ID,
                TRIP_ID,
                BUS_ID,
                ROUTE_ID,
                DRIVER_ID,
                data["EAR"],
                data["PERCLOS"],
                data["closure_duration"]
            )

        except Exception as error:

            print("Incident logging error:", error)

    # =================================================
    # LIVE CAMERA FRAME PROCESSING
    # =================================================

    def recv(self, frame):

        image = frame.to_ndarray(format="bgr24")

        height, width, _ = image.shape

        # RESIZE ONLY FOR MEDIAPIPE INFERENCE.
        # Keep original image for displaying the camera.

        if width > MAX_PROCESS_WIDTH:

            scale = MAX_PROCESS_WIDTH / width

            process_width = MAX_PROCESS_WIDTH
            process_height = int(height * scale)

            processing_image = cv2.resize(
                image,
                (process_width, process_height),
                interpolation=cv2.INTER_AREA
            )

        else:

            processing_image = image

        rgb_image = cv2.cvtColor(
            processing_image,
            cv2.COLOR_BGR2RGB
        )

        timestamp = int(time.monotonic() * 1000)

        if timestamp <= self.last_timestamp:
            timestamp = self.last_timestamp + 1

        self.last_timestamp = timestamp

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_image
        )

        results = self.face_landmarker.detect_for_video(
            mp_image,
            timestamp
        )

        # =================================================
        # FACE DETECTED
        # =================================================

        if results.face_landmarks:

            face = results.face_landmarks[0]

            # DRAW FEWER LANDMARKS TO REDUCE DISPLAY WORK.
            for point in face[::6]:

                x = int(point.x * width)
                y = int(point.y * height)

                cv2.circle(
                    image,
                    (x, y),
                    2,
                    (0, 255, 0),
                    -1
                )

            # FATIGUE DETECTION
            # Landmarks are normalized coordinates.
            data = self.detector.process(
                face,
                width,
                height
            )

            status = data["status"]

            # DRIVER ALARM - EXISTING BEHAVIOUR PRESERVED.
            self.update_alarm(status)

            # PASSENGER ALERT - CRITICAL TRANSITION ONLY.
            self.update_passenger_alert(status)

            # STATUS DISPLAY
            if status == "CRITICAL":

                alert_color = (0, 0, 255)
                alert_message = "CRITICAL ALERT! DRIVER FATIGUE!"

            elif status == "DROWSY":

                alert_color = (0, 200, 255)
                alert_message = "WARNING! DRIVER IS DROWSY"

            elif status == "NORMAL":

                alert_color = (0, 255, 0)
                alert_message = "NORMAL - DRIVER ALERT"

            else:

                alert_color = (255, 255, 0)
                alert_message = "CALIBRATING..."

            # ALERT BANNER
            cv2.rectangle(
                image,
                (0, 0),
                (width, 65),
                alert_color,
                -1
            )

            cv2.putText(
                image,
                alert_message,
                (15, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 0, 0),
                2
            )

            # FATIGUE METRICS
            lines = [
                f"EAR: {data['EAR']}",
                f"MAR: {data['MAR']}",
                f"PERCLOS: {data['PERCLOS']}%",
                f"Eye State: {data['EYE_STATE']}",
                f"Closure: {data['closure_duration']} sec",
                f"Status: {status}"
            ]

            y_position = 100

            for line in lines:

                cv2.putText(
                    image,
                    line,
                    (20, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    alert_color,
                    2
                )

                y_position += 30

            # THROTTLED INCIDENT LOGGING
            self.log_incident(status, data)

        # =================================================
        # NO FACE DETECTED
        # =================================================

        else:

            self.update_alarm("NO FACE")

            # Reset passenger alert transition state.
            # No passenger announcement is sent for NO FACE.
            self.last_passenger_status = "NO FACE"

            cv2.rectangle(
                image,
                (0, 0),
                (width, 65),
                (0, 0, 255),
                -1
            )

            cv2.putText(
                image,
                "NO FACE DETECTED",
                (20, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

        return av.VideoFrame.from_ndarray(
            image,
            format="bgr24"
        )
