import sqlite3
db = sqlite3.connect('/opt/fortune_almanac/users.db')
print("Tables in users.db:", db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())
db.close()

db2 = sqlite3.connect('/opt/fortune_almanac/almanac.db')
try:
    print("Tables in almanac.db:", db2.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())
except:
    print("almanac.db error or not found")
