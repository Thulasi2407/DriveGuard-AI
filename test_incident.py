
import sqlite3
from database.db import add_incident

connection = sqlite3.connect("database/driveguard.db")
cursor = connection.cursor()

cursor.execute("SELECT trip_id, bus_id, route_id, driver_id FROM trip_assignments ORDER BY trip_id DESC LIMIT 1")

trip = cursor.fetchone()
connection.close()

if trip is None:
    print("No trip found. Create a trip first.")
else:
    trip_id, bus_id, route_id, driver_id = trip

    incident_id = add_incident(
        "SESSION-001",
        trip_id,
        bus_id,
        route_id,
        driver_id,
        "DROWSY",
        0.18,
        35.5,
        2.5,
        "Driver drowsiness detected"
    )

    print("Fatigue incident saved successfully!")
    print("Incident ID:", incident_id)
