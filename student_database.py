import sqlite3
from flask import g

DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row # This allows treating rows as dictionaries
    return db

def close_db(exception=None):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT,
                email TEXT
            )
        ''')
        db.commit()

def add_user(username, password_hash, name=None, email=None):
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('INSERT INTO users (username, password, name, email) VALUES (?, ?, ?, ?)', (username, password_hash, name, email))
        db.commit()

def find_user_by_username(username):
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        return user if user else None

def get_user_data(user_id):
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('SELECT id, username, name, email FROM users WHERE id = ?', (user_id,))
        user_data = cursor.fetchone()
        return user_data if user_data else None

def update_user_data(user_id, name, email):
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('UPDATE users SET name = ?, email = ? WHERE id = ?', (name, email, user_id))
        db.commit()

def update_user_password(user_id, new_password_hash):
    with get_db() as db:
        cursor = db.cursor()
        cursor.execute('UPDATE users SET password = ? WHERE id = ?', (new_password_hash, user_id))
        db.commit()



