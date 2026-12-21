
import sqlite3
from database.db import add_trip

connection = sqlite3.connect("database/driveguard.db")
cursor = connection.cursor()

# Get existing fleet records
cursor.execute("SELECT bus_id FROM buses ORDER BY bus_id LIMIT 1")
bus_id = cursor.fetchone()[0]

cursor.execute("SELECT staff_id FROM staff WHERE role='DRIVER' ORDER BY staff_id LIMIT 1")
driver_id = cursor.fetchone()[0]

cursor.execute("SELECT staff_id FROM staff WHERE role='CONDUCTOR' ORDER BY staff_id LIMIT 1")
conductor_id = cursor.fetchone()[0]

cursor.execute("SELECT route_id FROM routes ORDER BY route_id LIMIT 1")
route_id = cursor.fetchone()[0]

connection.close()

# Create trip assignment
trip_id = add_trip(
    bus_id,
    route_id,
    driver_id,
    conductor_id,
    "2026-12-17",
    "09:00",
    "17:00"
)

print("Trip created successfully!")
print("Trip ID:", trip_id)
