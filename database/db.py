
import sqlite3
from pathlib import Path


# DATABASE PATH
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "driveguard.db"


# DATABASE CONNECTION
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# CREATE DATABASE TABLES
def create_tables():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS buses (
            bus_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_number TEXT UNIQUE NOT NULL,
            registration_number TEXT UNIQUE NOT NULL,
            capacity INTEGER
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS staff (
            staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('DRIVER', 'CONDUCTOR')),
            phone TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS routes (
            route_id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_name TEXT NOT NULL,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS trip_assignments (
            trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id INTEGER,
            route_id INTEGER,
            driver_id INTEGER,
            conductor_id INTEGER,
            service_date TEXT,
            start_time TEXT,
            end_time TEXT,

            FOREIGN KEY(bus_id) REFERENCES buses(bus_id),
            FOREIGN KEY(route_id) REFERENCES routes(route_id),
            FOREIGN KEY(driver_id) REFERENCES staff(staff_id),
            FOREIGN KEY(conductor_id) REFERENCES staff(staff_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
            monitoring_session TEXT,
            trip_id INTEGER,
            bus_id INTEGER,
            route_id INTEGER,
            driver_id INTEGER,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            fatigue_level TEXT,
            incident_status TEXT DEFAULT 'OPEN',
            ear REAL,
            perclos REAL,
            closure_duration REAL,
            acknowledged_by INTEGER,
            acknowledged_at TEXT,
            incident_message TEXT,

            FOREIGN KEY(trip_id)
                REFERENCES trip_assignments(trip_id),
            FOREIGN KEY(bus_id)
                REFERENCES buses(bus_id),
            FOREIGN KEY(route_id)
                REFERENCES routes(route_id),
            FOREIGN KEY(driver_id)
                REFERENCES staff(staff_id),
            FOREIGN KEY(acknowledged_by)
                REFERENCES staff(staff_id)
        )
        """)

        # PASSENGER SAFETY ALERTS
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS passenger_alerts (
            alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id INTEGER,
            alert_type TEXT NOT NULL
                CHECK(alert_type IN ('EMERGENCY', 'WARNING', 'INFO')),
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            alert_status TEXT NOT NULL DEFAULT 'ACTIVE'
                CHECK(alert_status IN ('ACTIVE', 'RESOLVED')),
            FOREIGN KEY(bus_id) REFERENCES buses(bus_id)
        )
        """)

        connection.commit()
        print("All database tables created successfully!")

    finally:
        connection.close()


# ADD BUS
def add_bus(bus_number, registration_number, capacity):

    bus_number = bus_number.strip()
    registration_number = registration_number.strip()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT bus_id FROM buses
            WHERE LOWER(bus_number) = LOWER(?)
            OR LOWER(registration_number) = LOWER(?)
        """, (bus_number, registration_number))

        if cursor.fetchone():
            raise ValueError("Bus number or registration number already exists.")

        cursor.execute("""
            INSERT INTO buses
            (bus_number, registration_number, capacity)
            VALUES (?, ?, ?)
        """, (bus_number, registration_number, capacity))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


# ADD STAFF
def add_staff(name, role, phone):

    name = name.strip()
    role = role.strip().upper()
    phone = phone.strip() if phone else ""

    if role not in ("DRIVER", "CONDUCTOR"):
        raise ValueError("Role must be DRIVER or CONDUCTOR.")

    if not name:
        raise ValueError("Staff name cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT staff_id FROM staff
            WHERE LOWER(TRIM(name)) = LOWER(?)
            AND role = ?
            AND COALESCE(TRIM(phone), '') = ?
        """, (name, role, phone))

        if cursor.fetchone():
            raise ValueError("This staff member already exists.")

        cursor.execute("""
            INSERT INTO staff (name, role, phone)
            VALUES (?, ?, ?)
        """, (name, role, phone))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


# ADD ROUTE
def add_route(route_name, origin, destination):

    route_name = route_name.strip()
    origin = origin.strip()
    destination = destination.strip()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT route_id FROM routes
            WHERE LOWER(TRIM(route_name)) = LOWER(?)
            AND LOWER(TRIM(origin)) = LOWER(?)
            AND LOWER(TRIM(destination)) = LOWER(?)
        """, (route_name, origin, destination))

        if cursor.fetchone():
            raise ValueError("This route already exists.")

        cursor.execute("""
            INSERT INTO routes
            (route_name, origin, destination)
            VALUES (?, ?, ?)
        """, (route_name, origin, destination))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


# ADD TRIP
def add_trip(
    bus_id,
    route_id,
    driver_id,
    conductor_id,
    service_date,
    start_time=None,
    end_time=None
):

    service_date = service_date.strip()

    start_time = start_time.strip() if start_time else None
    end_time = end_time.strip() if end_time else None

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT trip_id FROM trip_assignments
            WHERE bus_id = ?
            AND route_id = ?
            AND driver_id = ?
            AND conductor_id = ?
            AND service_date = ?
            AND start_time IS ?
            AND end_time IS ?
        """, (
            bus_id,
            route_id,
            driver_id,
            conductor_id,
            service_date,
            start_time,
            end_time
        ))

        if cursor.fetchone():
            raise ValueError("This trip assignment already exists.")

        cursor.execute("""
            INSERT INTO trip_assignments (
                bus_id,
                route_id,
                driver_id,
                conductor_id,
                service_date,
                start_time,
                end_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            bus_id,
            route_id,
            driver_id,
            conductor_id,
            service_date,
            start_time,
            end_time
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


# ADD FATIGUE INCIDENT
def add_incident(
    session,
    trip_id,
    bus_id,
    route_id,
    driver_id,
    fatigue_level,
    ear,
    perclos,
    closure_duration,
    message
):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO incidents (
                monitoring_session,
                trip_id,
                bus_id,
                route_id,
                driver_id,
                fatigue_level,
                ear,
                perclos,
                closure_duration,
                incident_message
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session,
            trip_id,
            bus_id,
            route_id,
            driver_id,
            fatigue_level,
            ear,
            perclos,
            closure_duration,
            message
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


# ACKNOWLEDGE FATIGUE INCIDENT
def acknowledge_incident(incident_id, conductor_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                i.incident_status,
                t.conductor_id,
                s.role
            FROM incidents i
            JOIN trip_assignments t
                ON i.trip_id = t.trip_id
            JOIN staff s
                ON s.staff_id = ?
            WHERE i.incident_id = ?
        """, (conductor_id, incident_id))

        record = cursor.fetchone()

        if record is None:
            return False, "Incident or conductor not found."

        incident_status, assigned_conductor, role = record

        if role != "CONDUCTOR":
            return False, "Only a conductor can acknowledge an incident."

        if assigned_conductor != conductor_id:
            return False, "Conductor is not assigned to this trip."

        if incident_status != "OPEN":
            return False, "Incident is already acknowledged."

        cursor.execute("""
            UPDATE incidents
            SET
                incident_status = 'ACKNOWLEDGED',
                acknowledged_by = ?,
                acknowledged_at = CURRENT_TIMESTAMP
            WHERE incident_id = ?
            AND incident_status = 'OPEN'
        """, (conductor_id, incident_id))

        connection.commit()

        if cursor.rowcount == 1:
            return True, "Incident acknowledged successfully."

        return False, "Incident could not be updated."

    finally:
        connection.close()


# RUN DATABASE DIRECTLY
if __name__ == "__main__":
    create_tables()


# =====================================================
# PASSENGER SAFETY ALERT FUNCTIONS
# =====================================================

def add_passenger_alert(bus_id, alert_type, title, message, created_by):
    """Create a bus-specific passenger safety announcement."""
    alert_type = alert_type.strip().upper()
    title = title.strip()
    message = message.strip()
    created_by = created_by.strip()

    if alert_type not in ("EMERGENCY", "WARNING", "INFO"):
        raise ValueError("Alert type must be EMERGENCY, WARNING or INFO.")
    if not title or not message or not created_by:
        raise ValueError("Title, message and creator are required.")

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO passenger_alerts
                (bus_id, alert_type, title, message, created_by)
            VALUES (?, ?, ?, ?, ?)
            """,
            (bus_id, alert_type, title, message, created_by)
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def resolve_passenger_alert(alert_id):
    """Mark a passenger alert as resolved."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE passenger_alerts
            SET alert_status = 'RESOLVED'
            WHERE alert_id = ? AND alert_status = 'ACTIVE'
            """,
            (alert_id,)
        )
        connection.commit()
        return cursor.rowcount == 1
    finally:
        connection.close()
