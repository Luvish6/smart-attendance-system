"""
Configuration Settings for Smart Attendance System

This file contains all configurable parameters for the application.
Modify these settings as needed for your environment.
"""

import os

# =============================================================================
# PATH CONFIGURATIONS
# =============================================================================

# Base directory (project root)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Data directory for storing faces, encodings, and database
DATA_DIR = os.path.join(BASE_DIR, 'data')

# Face images storage directory
FACES_DIR = os.path.join(DATA_DIR, 'faces')

# Face encodings directory
ENCODINGS_DIR = os.path.join(DATA_DIR, 'encodings')

# Encodings file path
ENCODINGS_FILE = os.path.join(ENCODINGS_DIR, 'known_faces.pkl')

# SQLite database path
DATABASE_PATH = os.path.join(DATA_DIR, 'attendance.db')

# =============================================================================
# CAMERA CONFIGURATIONS
# =============================================================================

# Camera index (0 for default webcam, 1 for external camera)
CAMERA_INDEX = 0

# Frame width and height
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# =============================================================================
# FACE RECOGNITION CONFIGURATIONS
# =============================================================================

# Recognition tolerance (lower = more strict, higher = more lenient)
# Recommended range: 0.4 to 0.6
# Default: 0.5
RECOGNITION_TOLERANCE = 0.5

# Face detection model: 'hog' (faster, CPU) or 'cnn' (accurate, GPU)
FACE_DETECTION_MODEL = 'hog'

# Number of face images to capture during registration
NUM_FACE_SAMPLES = 10

# Minimum face size for detection (pixels)
MIN_FACE_SIZE = 50

# =============================================================================
# FLASK CONFIGURATIONS
# =============================================================================

# Flask secret key for session management
SECRET_KEY = 'your-secret-key-change-in-production'

# Debug mode (set to False in production)
DEBUG = True

# Host and port
HOST = '0.0.0.0'
PORT = 5000

# =============================================================================
# ATTENDANCE CONFIGURATIONS
# =============================================================================

# Time format for attendance records
TIME_FORMAT = '%H:%M:%S'

# Date format for attendance records
DATE_FORMAT = '%Y-%m-%d'

# Cooldown period between marking attendance for same person (seconds)
# This prevents rapid duplicate entries
ATTENDANCE_COOLDOWN = 60
