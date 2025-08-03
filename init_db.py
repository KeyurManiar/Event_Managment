import sqlite3

conn = sqlite3.connect('database.db')
c = conn.cursor()

# Drop the tables if they already exist (optional cleanup)
c.execute('DROP TABLE IF EXISTS students')
c.execute('DROP TABLE IF EXISTS admins')
c.execute('DROP TABLE IF EXISTS events')
c.execute('DROP TABLE IF EXISTS registrations')

# Create tables
c.execute('''
    CREATE TABLE students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
''')

c.execute('''
    CREATE TABLE admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
''')

c.execute('''
    CREATE TABLE events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        date TEXT,
        charge INTEGER
    )
''')

c.execute('''
    CREATE TABLE registrations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        event_id INTEGER,
        paid INTEGER,
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(event_id) REFERENCES events(id)
    )
''')

conn.commit()
conn.close()

print("✅ Database and tables created successfully.")
