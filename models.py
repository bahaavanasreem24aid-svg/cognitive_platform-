import sqlite3
import os

DB_PATH = 'database.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Users table with email support
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Contracts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            client TEXT NOT NULL,
            status TEXT NOT NULL,
            date_created TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            assignee TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL
        )
    ''')
    
    # Work Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS work_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            technician TEXT NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL
        )
    ''')

    # Activity Log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Check if we need to migrate or just seed
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'email' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN email TEXT UNIQUE")
    if 'notify_contracts' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN notify_contracts INTEGER DEFAULT 1")
    if 'notify_jobs' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN notify_jobs INTEGER DEFAULT 1")
    if 'notify_digest' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN notify_digest INTEGER DEFAULT 0")
    if 'theme' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN theme TEXT DEFAULT 'light'")

    # Seed default data
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] <= 3: # Allow re-seeding if we only have the defaults
        cursor.execute("INSERT OR IGNORE INTO users (username, email, password, role) VALUES ('admin', 'admin@forge.com', 'admin123', 'Admin')")
        cursor.execute("INSERT OR IGNORE INTO users (username, email, password, role) VALUES ('manager', 'manager@forge.com', 'manager123', 'Manager')")
        cursor.execute("INSERT OR IGNORE INTO users (username, email, password, role) VALUES ('employee', 'emp@forge.com', 'employee123', 'Employee')")
        cursor.execute("INSERT OR IGNORE INTO users (username, email, password, role) VALUES ('contractor', 'contractor@forge.com', 'contractor123', 'Contractor')")
        cursor.execute("INSERT OR IGNORE INTO users (username, email, password, role) VALUES ('user_vetias', 'bahaavanasreem24@vetias.ac.in', 'password123', 'Admin')")
        
        # Check if other tables have data
        cursor.execute('SELECT COUNT(*) FROM contracts')
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO contracts (title, client, status) VALUES ('Project Alpha', 'Global Tech', 'Active')")
            cursor.execute("INSERT INTO contracts (title, client, status) VALUES ('Cloud Migration', 'Finance Inc', 'Pending')")
        
        cursor.execute('SELECT COUNT(*) FROM jobs')
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO jobs (title, assignee, priority, status) VALUES ('UI Design', 'John Doe', 'High', 'In Progress')")
            cursor.execute("INSERT INTO jobs (title, assignee, priority, status) VALUES ('API Integration', 'Jane Smith', 'Medium', 'Pending')")
        
        cursor.execute('SELECT COUNT(*) FROM work_orders')
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO work_orders (title, technician, due_date, status) VALUES ('Server Maintenance', 'Mike Ross', '2026-03-15', 'Scheduled')")
        
    conn.commit()
    conn.close()

if __name__ == '__main__':
    # Delete the old DB to ensure clean migration for this demo purpose if needed
    # Or just run the init_db which now handles migration
    init_db()
