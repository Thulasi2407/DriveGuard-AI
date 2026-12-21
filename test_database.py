
from database.db import (
    create_tables,
    add_bus,
    add_staff,
    add_route
)

create_tables()

try:
    add_bus("BUS-102", "TS10CD5678", 50)
    print("Bus added successfully!")
except Exception as e:
    print("Bus:", e)

try:
    add_staff("Ravi", "DRIVER", "9876543210")
    print("Driver added successfully!")
except Exception as e:
    print("Driver:", e)

try:
    add_staff("Kiran", "CONDUCTOR", "9876543211")
    print("Conductor added successfully!")
except Exception as e:
    print("Conductor:", e)

try:
    add_route("Route 2", "Hyderabad", "Warangal")
    print("Route added successfully!")
except Exception as e:
    print("Route:", e)

print("Fleet database testing completed!")
