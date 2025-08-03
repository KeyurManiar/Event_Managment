import sqlite3

conn = sqlite3.connect('events.db')
c = conn.cursor()
c.execute("INSERT INTO admins (username, password) VALUES (?, ?)", ('admin', 'admin123'))
conn.commit()
conn.close()
print("Admin created: username=admin, password=admin123")