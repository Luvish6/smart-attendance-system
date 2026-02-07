"""
Face Recognition & Attendance Module for Smart Attendance System

This module handles live face recognition and attendance marking using
OpenCV's Haar Cascade for detection and histogram-based encoding for matching.

Author: Smart Attendance System
"""

import cv2
import os
import sys
import time
from datetime import datetime
import numpy as np

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT,
    RECOGNITION_TOLERANCE, ATTENDANCE_COOLDOWN
)
from modules.face_encoder import load_encodings, get_face_encoding, compare_faces
from database.db_handler import mark_attendance


# Global variable to store camera instance for Flask streaming
camera = None

# Track last attendance time per user (for cooldown)
last_attendance_time = {}

# Load Haar Cascade for face detection
FACE_CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(FACE_CASCADE_PATH)


def get_camera():
    """
    Get or create camera instance.
    
    Returns:
        cv2.VideoCapture: Camera object
    """
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(CAMERA_INDEX)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    return camera


def release_camera():
    """Release the camera resource."""
    global camera
    if camera is not None:
        camera.release()
        camera = None


def recognize_face(face_encoding, known_data):
    """
    Compare a face encoding against known encodings.
    
    Args:
        face_encoding: Face encoding vector
        known_data (dict): Dictionary with 'encodings', 'ids', 'names'
        
    Returns:
        tuple: (user_id, name, confidence) or (None, None, 0) if not recognized
    """
    if len(known_data['encodings']) == 0:
        return None, None, 0
    
    best_match_idx = -1
    best_similarity = 0
    
    # Compare against all known encodings
    for i, known_encoding in enumerate(known_data['encodings']):
        is_match, similarity = compare_faces(
            face_encoding, 
            known_encoding, 
            threshold=RECOGNITION_TOLERANCE
        )
        
        if similarity > best_similarity:
            best_similarity = similarity
            if is_match:
                best_match_idx = i
    
    if best_match_idx >= 0:
        user_id = known_data['ids'][best_match_idx]
        name = known_data['names'][best_match_idx]
        return user_id, name, best_similarity
    
    return None, None, 0


def can_mark_attendance(user_id):
    """
    Check if enough time has passed since last attendance for this user.
    """
    global last_attendance_time
    
    current_time = time.time()
    
    if user_id in last_attendance_time:
        elapsed = current_time - last_attendance_time[user_id]
        if elapsed < ATTENDANCE_COOLDOWN:
            return False
    
    return True


def update_attendance_time(user_id):
    """Update the last attendance time for a user."""
    global last_attendance_time
    last_attendance_time[user_id] = time.time()


def process_frame(frame, known_data):
    """
    Process a single frame for face recognition.
    
    Args:
        frame: OpenCV image frame
        known_data (dict): Known face encodings data
        
    Returns:
        tuple: (processed_frame, recognition_results)
    """
    # Convert to grayscale for face detection
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(50, 50)
    )
    
    recognition_results = []
    
    for (x, y, w, h) in faces:
        # Extract face region
        face_img = frame[y:y+h, x:x+w]
        
        # Get face encoding
        face_encoding = get_face_encoding(face_img)
        
        # Recognize face
        user_id, name, confidence = recognize_face(face_encoding, known_data)
        
        if user_id:
            # Known face - Green
            color = (0, 255, 0)
            label = f"{name} ({confidence:.0%})"
            
            # Try to mark attendance
            if can_mark_attendance(user_id):
                success, message = mark_attendance(user_id, name)
                if success:
                    update_attendance_time(user_id)
                    label += " [MARKED]"
            
            recognition_results.append({
                'user_id': user_id,
                'name': name,
                'confidence': confidence,
                'recognized': True
            })
        else:
            # Unknown face - Red
            color = (0, 0, 255)
            label = "Unknown"
            recognition_results.append({
                'user_id': None,
                'name': 'Unknown',
                'confidence': 0,
                'recognized': False
            })
        
        # Draw rectangle around face
        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
        
        # Draw label background
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)[0]
        cv2.rectangle(frame, (x, y+h), (x + label_size[0] + 10, y+h+30), color, cv2.FILLED)
        
        # Put label text
        cv2.putText(frame, label, (x + 5, y+h+20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    return frame, recognition_results


def generate_frames():
    """
    Generator function for Flask video streaming.
    Yields JPEG-encoded frames with face recognition.
    
    Yields:
        bytes: JPEG-encoded frame data
    """
    # Load known face encodings
    known_data = load_encodings()
    
    if len(known_data['encodings']) == 0:
        print("[WARNING] No face encodings loaded. Train the system first.")
    
    cam = get_camera()
    
    if not cam.isOpened():
        print("[ERROR] Could not open camera")
        return
    
    frame_count = 0
    process_every_n = 3  # Process every 3rd frame for performance
    last_results = []
    
    while True:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Failed to read frame")
            break
        
        # Flip frame for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Process frame for recognition (not every frame for performance)
        if frame_count % process_every_n == 0:
            frame, last_results = process_frame(frame, known_data)
        else:
            # Just draw the last detected faces
            pass
        
        frame_count += 1
        
        # Add timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cv2.putText(frame, timestamp, (10, FRAME_HEIGHT - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Add status text
        status = f"Trained faces: {len(known_data['encodings'])}"
        cv2.putText(frame, status, (10, 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # Encode frame to JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


def run_recognition_standalone():
    """
    Run face recognition in standalone mode (for testing).
    Opens camera window and marks attendance.
    """
    print("[INFO] Starting standalone face recognition")
    print("[INFO] Press 'q' to quit")
    
    # Load known face encodings
    known_data = load_encodings()
    
    if len(known_data['encodings']) == 0:
        print("[WARNING] No face encodings found. Please train the system first.")
        print("[INFO] Running in detection-only mode...")
    
    print(f"[INFO] Loaded {len(known_data['encodings'])} face encodings")
    
    cam = get_camera()
    
    if not cam.isOpened():
        print("[ERROR] Could not open camera")
        return
    
    try:
        while True:
            ret, frame = cam.read()
            if not ret:
                break
            
            # Flip frame
            frame = cv2.flip(frame, 1)
            
            # Process frame
            frame, results = process_frame(frame, known_data)
            
            # Add instructions
            cv2.putText(frame, "Press 'q' to quit", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # Show frame
            cv2.imshow('Face Recognition - Attendance System', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    finally:
        release_camera()
        cv2.destroyAllWindows()


# For standalone testing
if __name__ == '__main__':
    run_recognition_standalone()
