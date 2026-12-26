import sqlite3
import os

db_path = r"c:\Users\fan\Desktop\截图\b\backend\users.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE oracle_orders ADD COLUMN generate_status INTEGER DEFAULT 0")
    print("Successfully added generate_status to oracle_orders.")
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e).lower():
        print("Column generate_status already exists.")
    else:
        print("Error:", e)

conn.commit()
conn.close()
