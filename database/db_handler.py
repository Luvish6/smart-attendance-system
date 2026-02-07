"""
Database Handler Module for Smart Attendance System

This module handles all SQLite database operations including:
- Database initialization
- User management (add, get, list)
- Attendance management (mark, check duplicates, retrieve records)

Author: Smart Attendance System
"""

import sqlite3
import os
from datetime import datetime
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATABASE_PATH, DATA_DIR, DATE_FORMAT, TIME_FORMAT


def get_connection():
    """
    Create and return a database connection.
    
    Returns:
        sqlite3.Connection: Database connection object
    """
    # Ensure data directory exists
    os.makedirs(DATA_DIR, exist_ok=True)
    
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn


def init_db():
    """
    Initialize the database with required tables.
    Creates 'users', 'attendance', and 'app_users' tables if they don't exist.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table (for face registration - students/employees)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create attendance table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # Create app_users table (for login authentication)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS app_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create index for faster queries
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_attendance_date 
        ON attendance (date)
    ''')
    
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_attendance_user_date 
        ON attendance (user_id, date)
    ''')
    
    conn.commit()
    
    # Create default admin account if not exists
    cursor.execute('SELECT COUNT(*) FROM app_users WHERE username = ?', ('admin',))
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            'INSERT INTO app_users (username, password, role, name) VALUES (?, ?, ?, ?)',
            ('admin', 'admin123', 'admin', 'Administrator')
        )
        conn.commit()
        print("[INFO] Default admin account created (username: admin, password: admin123)")
    
    conn.close()
    print("[INFO] Database initialized successfully.")


def add_user(user_id, name):
    """
    Add a new user to the database.
    
    Args:
        user_id (str): Unique identifier for the user
        name (str): Name of the user
        
    Returns:
        bool: True if successful, False if user already exists
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            'INSERT INTO users (user_id, name) VALUES (?, ?)',
            (user_id, name)
        )
        conn.commit()
        print(f"[INFO] User '{name}' (ID: {user_id}) added successfully.")
        return True
    except sqlite3.IntegrityError:
        print(f"[WARNING] User with ID '{user_id}' already exists.")
        return False
    finally:
        conn.close()


def get_user(user_id):
    """
    Retrieve a user by their ID.
    
    Args:
        user_id (str): User's unique identifier
        
    Returns:
        dict: User data or None if not found
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def get_all_users():
    """
    Retrieve all registered users.
    
    Returns:
        list: List of user dictionaries
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users ORDER BY name')
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def delete_user(user_id):
    """
    Delete a user from the database.
    
    Args:
        user_id (str): User's unique identifier
        
    Returns:
        bool: True if deleted, False if user not found
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted


def is_attendance_marked(user_id, date=None):
    """
    Check if attendance is already marked for a user on a given date.
    
    Args:
        user_id (str): User's unique identifier
        date (str): Date to check (defaults to today)
        
    Returns:
        bool: True if attendance already marked, False otherwise
    """
    if date is None:
        date = datetime.now().strftime(DATE_FORMAT)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT COUNT(*) FROM attendance WHERE user_id = ? AND date = ?',
        (user_id, date)
    )
    count = cursor.fetchone()[0]
    conn.close()
    
    return count > 0


def mark_attendance(user_id, name):
    """
    Mark attendance for a user.
    Prevents duplicate entries for the same day.
    
    Args:
        user_id (str): User's unique identifier
        name (str): Name of the user
        
    Returns:
        tuple: (success: bool, message: str)
    """
    current_date = datetime.now().strftime(DATE_FORMAT)
    current_time = datetime.now().strftime(TIME_FORMAT)
    
    # Check for duplicate attendance
    if is_attendance_marked(user_id, current_date):
        return False, f"Attendance already marked for {name} today."
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        'INSERT INTO attendance (user_id, name, date, time) VALUES (?, ?, ?, ?)',
        (user_id, name, current_date, current_time)
    )
    conn.commit()
    conn.close()
    
    message = f"Attendance marked for {name} at {current_time}"
    print(f"[INFO] {message}")
    return True, message


def get_attendance_records(date=None):
    """
    Retrieve attendance records, optionally filtered by date.
    
    Args:
        date (str): Filter by date (optional, format: YYYY-MM-DD)
        
    Returns:
        list: List of attendance record dictionaries
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    if date:
        cursor.execute(
            'SELECT * FROM attendance WHERE date = ? ORDER BY time DESC',
            (date,)
        )
    else:
        cursor.execute(
            'SELECT * FROM attendance ORDER BY date DESC, time DESC'
        )
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_today_attendance():
    """
    Get today's attendance records.
    
    Returns:
        list: List of today's attendance records
    """
    today = datetime.now().strftime(DATE_FORMAT)
    return get_attendance_records(today)


def get_attendance_count(date=None):
    """
    Get the count of attendance records for a given date.
    
    Args:
        date (str): Date to count (defaults to today)
        
    Returns:
        int: Number of attendance records
    """
    if date is None:
        date = datetime.now().strftime(DATE_FORMAT)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT COUNT(*) FROM attendance WHERE date = ?',
        (date,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    
    return count


# =============================================================================
# Authentication Functions (for app_users table)
# =============================================================================

def verify_login(username, password):
    """
    Verify login credentials against app_users table.
    
    Args:
        username (str): Username to check
        password (str): Password to verify
        
    Returns:
        dict: User data if valid, None if invalid
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT * FROM app_users WHERE username = ? AND password = ?',
        (username, password)
    )
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def add_app_user(username, password, role, name):
    """
    Add a new app user (admin or student).
    
    Args:
        username (str): Unique username
        password (str): Password
        role (str): 'admin' or 'student'
        name (str): Display name
        
    Returns:
        bool: True if successful, False if username exists
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            'INSERT INTO app_users (username, password, role, name) VALUES (?, ?, ?, ?)',
            (username, password, role, name)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_app_users():
    """
    Get all app users (for admin view).
    
    Returns:
        list: List of app user dictionaries
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, username, role, name, created_at FROM app_users ORDER BY role, name')
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def delete_app_user(user_id):
    """
    Delete an app user by ID.
    
    Args:
        user_id (int): User ID to delete
        
    Returns:
        bool: True if deleted
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM app_users WHERE id = ?', (user_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted


# Initialize database when module is imported
if __name__ == '__main__':
    init_db()
    print("Database setup complete!")
