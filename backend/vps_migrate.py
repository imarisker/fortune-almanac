import sqlite3
try:
    db = sqlite3.connect('/opt/fortune_almanac/users.db')
    db.execute('ALTER TABLE oracle_orders ADD COLUMN generate_status INTEGER DEFAULT 0')
    db.commit()
    print("Migrated VPS DB successfully")
except Exception as e:
    print("VPS DB Migration Error:", e)
finally:
    db.close()
