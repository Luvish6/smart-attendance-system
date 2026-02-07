"""
Face Registration Module for Smart Attendance System

This module handles face capture and registration:
- Opens camera for face capture
- Detects faces in real-time
- Saves multiple face images per user
- Validates face quality before saving

Author: Smart Attendance System
"""

import cv2
import os
import sys
import time

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, 
    FACES_DIR, NUM_FACE_SAMPLES, MIN_FACE_SIZE
)
from utils.helpers import ensure_directory, get_user_face_dir


# Load Haar Cascade for face detection
FACE_CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(FACE_CASCADE_PATH)


def capture_faces(user_id, name, num_samples=None):
    """
    Capture face images for a user from webcam.
    
    Args:
        user_id (str): Unique identifier for the user
        name (str): Name of the user
        num_samples (int): Number of face samples to capture (default from config)
        
    Returns:
        tuple: (success: bool, message: str, count: int)
    """
    if num_samples is None:
        num_samples = NUM_FACE_SAMPLES
    
    # Ensure faces directory exists
    ensure_directory(FACES_DIR)
    user_face_dir = get_user_face_dir(user_id, FACES_DIR)
    
    # Initialize camera
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    
    if not cap.isOpened():
        return False, "Could not open camera", 0
    
    print(f"[INFO] Starting face capture for {name} (ID: {user_id})")
    print(f"[INFO] Press 'q' to quit early, 'c' to capture manually")
    
    captured_count = 0
    frame_count = 0
    auto_capture_interval = 15  # Capture every N frames
    
    try:
        while captured_count < num_samples:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Convert to grayscale for face detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(MIN_FACE_SIZE, MIN_FACE_SIZE)
            )
            
            # Draw rectangles around detected faces
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            # Display status
            status_text = f"Captured: {captured_count}/{num_samples}"
            cv2.putText(frame, status_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"User: {name}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            if len(faces) == 0:
                cv2.putText(frame, "No face detected", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            elif len(faces) > 1:
                cv2.putText(frame, "Multiple faces detected - show only one", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            else:
                cv2.putText(frame, "Face detected - Capturing...", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Auto-capture if single face detected
            if len(faces) == 1 and frame_count % auto_capture_interval == 0:
                (x, y, w, h) = faces[0]
                
                # Validate face size
                if w >= MIN_FACE_SIZE and h >= MIN_FACE_SIZE:
                    # Save the face region
                    face_img = frame[y:y+h, x:x+w]
                    filename = os.path.join(user_face_dir, f"{user_id}_{captured_count+1}.jpg")
                    cv2.imwrite(filename, face_img)
                    captured_count += 1
                    print(f"[INFO] Captured image {captured_count}/{num_samples}")
                    
                    # Visual feedback
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 3)
                    time.sleep(0.1)  # Brief pause for feedback
            
            # Show frame
            cv2.imshow(f'Face Registration - {name}', frame)
            frame_count += 1
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("[INFO] Face capture cancelled by user")
                break
            elif key == ord('c') and len(faces) == 1:
                # Manual capture
                (x, y, w, h) = faces[0]
                face_img = frame[y:y+h, x:x+w]
                filename = os.path.join(user_face_dir, f"{user_id}_{captured_count+1}.jpg")
                cv2.imwrite(filename, face_img)
                captured_count += 1
                print(f"[INFO] Manual capture - Image {captured_count}/{num_samples}")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
    
    if captured_count >= num_samples:
        return True, f"Successfully captured {captured_count} images", captured_count
    elif captured_count > 0:
        return True, f"Captured {captured_count} images (less than target)", captured_count
    else:
        return False, "No face images captured", 0


def delete_user_faces(user_id):
    """
    Delete all face images for a user.
    
    Args:
        user_id (str): User's unique identifier
        
    Returns:
        bool: True if successful
    """
    user_face_dir = os.path.join(FACES_DIR, str(user_id))
    
    if not os.path.exists(user_face_dir):
        return False
    
    # Delete all files in the directory
    for filename in os.listdir(user_face_dir):
        file_path = os.path.join(user_face_dir, filename)
        if os.path.isfile(file_path):
            os.remove(file_path)
    
    # Remove the directory
    os.rmdir(user_face_dir)
    print(f"[INFO] Deleted face images for user {user_id}")
    return True


def get_registered_users():
    """
    Get list of user IDs that have registered face images.
    
    Returns:
        list: List of user IDs with face images
    """
    if not os.path.exists(FACES_DIR):
        return []
    
    users = []
    for item in os.listdir(FACES_DIR):
        item_path = os.path.join(FACES_DIR, item)
        if os.path.isdir(item_path):
            # Check if directory has any images
            images = [f for f in os.listdir(item_path) if f.endswith(('.jpg', '.png', '.jpeg'))]
            if images:
                users.append(item)
    
    return users


# For standalone testing
if __name__ == '__main__':
    print("Face Registration Module Test")
    print("=" * 40)
    
    test_id = input("Enter test User ID: ").strip()
    test_name = input("Enter test Name: ").strip()
    
    if test_id and test_name:
        success, message, count = capture_faces(test_id, test_name, num_samples=5)
        print(f"\nResult: {message}")
    else:
        print("Invalid input")
