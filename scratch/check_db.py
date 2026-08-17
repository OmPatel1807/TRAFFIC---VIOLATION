import sqlite3
import os

db_path = os.path.join("backend", "evidence.db")
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM evidence WHERE violation_type = 'Illegal Parking'")
    count = c.fetchone()[0]
    print(f"Illegal Parking count in DB: {count}")
    
    c.execute("SELECT DISTINCT violation_type FROM evidence")
    types = [r[0] for r in c.fetchall()]
    print(f"Current violation types in DB: {types}")
    
    conn.close()
else:
    print("Database not found.")
