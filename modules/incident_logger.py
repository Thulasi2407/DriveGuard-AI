
import time
from database.db import add_incident


class IncidentLogger:

    def __init__(self, cooldown=30):
        self.cooldown = cooldown
        self.last_logged_time = 0

    def log_incident(
        self,
        status,
        session,
        trip_id,
        bus_id,
        route_id,
        driver_id,
        ear,
        perclos,
        closure_duration
    ):

        current_time = time.monotonic()

        if status not in ["DROWSY", "CRITICAL"]:
            return False

        if current_time - self.last_logged_time < self.cooldown:
            return False

        message = (
            f"Driver fatigue detected: {status}. "
            f"EAR={ear}, PERCLOS={perclos}%"
        )

        incident_id = add_incident(
            session,
            trip_id,
            bus_id,
            route_id,
            driver_id,
            status,
            ear,
            perclos,
            closure_duration,
            message
        )

        self.last_logged_time = current_time

        print(
            f"Incident saved successfully! "
            f"Incident ID: {incident_id}, Status: {status}"
        )

        return True
