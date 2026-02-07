"""
Authentication Module for Smart Attendance System

This module handles user authentication and role-based access control.
Simple session-based login without password hashing (for demo purposes).

Author: Smart Attendance System
"""

from functools import wraps
from flask import session, redirect, url_for, flash


def login_user(username, user_data):
    """
    Log in a user by setting session data.
    
    Args:
        username (str): User's username
        user_data (dict): User data from database
    """
    session['logged_in'] = True
    session['username'] = username
    session['role'] = user_data['role']
    session['name'] = user_data['name']
    session['user_id'] = user_data['id']


def logout_user():
    """Clear session data to log out user."""
    session.clear()


def is_logged_in():
    """Check if a user is currently logged in."""
    return session.get('logged_in', False)


def get_current_user():
    """Get current logged-in user info."""
    if is_logged_in():
        return {
            'username': session.get('username'),
            'role': session.get('role'),
            'name': session.get('name'),
            'user_id': session.get('user_id')
        }
    return None


def is_admin():
    """Check if current user is an admin."""
    return session.get('role') == 'admin'


def is_student():
    """Check if current user is a student."""
    return session.get('role') == 'student'


def login_required(f):
    """
    Decorator to require login for a route.
    Redirects to login page if not logged in.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_logged_in():
            flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator to require admin role for a route.
    Redirects to student dashboard if user is not admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_logged_in():
            flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        if not is_admin():
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('student_dashboard'))
        return f(*args, **kwargs)
    return decorated_function


def student_required(f):
    """
    Decorator to require student role for a route.
    Admins can also access student routes.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_logged_in():
            flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        # Both students and admins can access student routes
        return f(*args, **kwargs)
    return decorated_function
