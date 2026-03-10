import sqlite3
import os

DB_FILENAME = 'email_history.db'

def init_db():
    conn = sqlite3.connect(DB_FILENAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            label TEXT NOT NULL,
            category TEXT,
            probability REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_record(message, label, category, probability):
    conn = sqlite3.connect(DB_FILENAME)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO history (message, label, category, probability)
        VALUES (?, ?, ?, ?)
    ''', (message, label, category, probability))
    conn.commit()
    conn.close()

def get_history(limit=200):
    conn = sqlite3.connect(DB_FILENAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM history ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def get_counts():
    conn = sqlite3.connect(DB_FILENAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM history WHERE label != 'Safe'")
    spam_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM history")
    total_count = cursor.fetchone()[0]
    conn.close()
    return spam_count, total_count - spam_count, total_count

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
