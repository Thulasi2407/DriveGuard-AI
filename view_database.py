
from database.db import get_connection, create_tables

create_tables()

connection = get_connection()
cursor = connection.cursor()

tables = [
    "buses",
    "staff",
    "routes",
    "trip_assignments",
    "incidents"
]

for table in tables:

    print("\n==========", table.upper(), "==========")

    cursor.execute(f"SELECT * FROM {table}")

    rows = cursor.fetchall()

    if rows:
        for row in rows:
            print(row)
    else:
        print("No records found.")

connection.close()
