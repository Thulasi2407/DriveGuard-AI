import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
ALERT_DB = BASE_DIR / "database" / "passenger_alerts.db"
def publish_camera_status(status):
    if not status:
        return

    try:
        initialize_alert_database()

        with sqlite3.connect(ALERT_DB, timeout=10) as conn:
            current = conn.execute(
                "SELECT status FROM camera_live_status WHERE id = 1"
            ).fetchone()

            if current is None or current[0] != status:
                conn.execute("""
                    INSERT INTO camera_live_status (id, status, updated_at)
                    VALUES (1, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        status = excluded.status,
                        updated_at = excluded.updated_at
                """, (status, datetime.now().isoformat(timespec="seconds")))

                conn.commit()

    except Exception as error:
        print("Camera status publishing error:", error)

def initialize_alert_database():
    ALERT_DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(ALERT_DB, timeout=10) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS passenger_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                consumed INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS camera_live_status (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                status TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            INSERT OR IGNORE INTO camera_live_status (id, status, updated_at)
            VALUES (1, 'IDLE', ?)
        """, (datetime.now().isoformat(timespec="seconds"),))
        conn.commit()


def publish_camera_status(status):
    if not status:
        return
    try:
        initialize_alert_database()
        with sqlite3.connect(ALERT_DB, timeout=10) as conn:
            current = conn.execute(
                "SELECT status FROM camera_live_status WHERE id = 1"
            ).fetchone()
            if current is None or current[0] != status:
                conn.execute("""
                    INSERT INTO camera_live_status (id, status, updated_at)
                    VALUES (1, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        status = excluded.status,
                        updated_at = excluded.updated_at
                """, (status, datetime.now().isoformat(timespec="seconds")))
                conn.commit()
                print("CAMERA STATUS UPDATED:", status)
    except Exception as error:
        print("Camera status publishing error:", error)


def get_camera_status():
    try:
        initialize_alert_database()
        with sqlite3.connect(ALERT_DB, timeout=10) as conn:
            row = conn.execute(
                "SELECT status FROM camera_live_status WHERE id = 1"
            ).fetchone()
        return row[0] if row else "IDLE"
    except Exception as error:
        print("Camera status reading error:", error)
        return "UNKNOWN"


def publish_passenger_alert(status):
    if status != "CRITICAL":
        return
    try:
        initialize_alert_database()
        with sqlite3.connect(ALERT_DB, timeout=10) as conn:
            conn.execute("""
                INSERT INTO passenger_alerts (status, created_at, consumed)
                VALUES (?, ?, 0)
            """, ("CRITICAL", datetime.now().isoformat(timespec="seconds")))
            conn.commit()
        print("CRITICAL PASSENGER ALERT SAVED SUCCESSFULLY")
    except Exception as error:
        print("Passenger alert publishing error:", error)


def get_passenger_alerts():
    try:
        initialize_alert_database()
        with sqlite3.connect(ALERT_DB, timeout=10) as conn:
            conn.row_factory = sqlite3.Row
            alerts = conn.execute("""
                SELECT id, status FROM passenger_alerts
                WHERE consumed = 0 ORDER BY id ASC
            """).fetchall()
            if alerts:
                ids = [row["id"] for row in alerts]
                placeholders = ",".join("?" for _ in ids)
                conn.execute(
                    f"UPDATE passenger_alerts SET consumed = 1 WHERE id IN ({placeholders})",
                    ids
                )
                conn.commit()
            results = [row["status"] for row in alerts]
            if results:
                print("DASHBOARD RECEIVED PASSENGER ALERT:", results)
            return results
    except Exception as error:
        print("Passenger alert reading error:", error)
        return []
