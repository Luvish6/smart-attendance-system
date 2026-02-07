"""
Utility Helper Functions for Smart Attendance System

This module contains common utility functions used across the application.

Author: Smart Attendance System
"""

import os
from datetime import datetime
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATE_FORMAT, TIME_FORMAT


def get_current_date():
    """
    Get current date in configured format.
    
    Returns:
        str: Current date string (e.g., '2026-02-06')
    """
    return datetime.now().strftime(DATE_FORMAT)


def get_current_time():
    """
    Get current time in configured format.
    
    Returns:
        str: Current time string (e.g., '14:30:45')
    """
    return datetime.now().strftime(TIME_FORMAT)


def get_current_datetime():
    """
    Get current date and time as formatted string.
    
    Returns:
        str: Date and time string (e.g., '2026-02-06 14:30:45')
    """
    return datetime.now().strftime(f"{DATE_FORMAT} {TIME_FORMAT}")


def ensure_directory(path):
    """
    Create directory if it doesn't exist.
    
    Args:
        path (str): Directory path to create
        
    Returns:
        str: The path that was created/verified
    """
    os.makedirs(path, exist_ok=True)
    return path


def get_user_face_dir(user_id, base_dir):
    """
    Get the directory path for a user's face images.
    Creates the directory if it doesn't exist.
    
    Args:
        user_id (str): User's unique identifier
        base_dir (str): Base faces directory
        
    Returns:
        str: Path to user's face directory
    """
    user_dir = os.path.join(base_dir, str(user_id))
    return ensure_directory(user_dir)


def count_files_in_directory(directory, extension=None):
    """
    Count files in a directory, optionally filtering by extension.
    
    Args:
        directory (str): Directory path
        extension (str): File extension to filter (e.g., '.jpg')
        
    Returns:
        int: Number of files
    """
    if not os.path.exists(directory):
        return 0
    
    files = os.listdir(directory)
    
    if extension:
        files = [f for f in files if f.lower().endswith(extension.lower())]
    
    return len(files)


def format_attendance_record(record):
    """
    Format an attendance record for display.
    
    Args:
        record (dict): Attendance record from database
        
    Returns:
        str: Formatted string
    """
    return f"{record['name']} (ID: {record['user_id']}) - {record['date']} at {record['time']}"


def validate_user_id(user_id):
    """
    Validate user ID format.
    
    Args:
        user_id (str): User ID to validate
        
    Returns:
        tuple: (is_valid: bool, message: str)
    """
    if not user_id:
        return False, "User ID cannot be empty"
    
    if len(user_id) < 2:
        return False, "User ID must be at least 2 characters"
    
    if not user_id.replace('_', '').replace('-', '').isalnum():
        return False, "User ID can only contain letters, numbers, underscores, and hyphens"
    
    return True, "Valid"


def validate_name(name):
    """
    Validate user name format.
    
    Args:
        name (str): Name to validate
        
    Returns:
        tuple: (is_valid: bool, message: str)
    """
    if not name:
        return False, "Name cannot be empty"
    
    if len(name) < 2:
        return False, "Name must be at least 2 characters"
    
    if len(name) > 100:
        return False, "Name is too long (max 100 characters)"
    
    return True, "Valid"
