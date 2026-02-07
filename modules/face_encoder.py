"""
Face Encoding Module for Smart Attendance System

This module handles face encoding operations using OpenCV's DNN face detector
and a simple encoding approach that doesn't require dlib.

Author: Smart Attendance System
"""

import os
import pickle
import sys
import cv2
import numpy as np

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import FACES_DIR, ENCODINGS_DIR, ENCODINGS_FILE
from utils.helpers import ensure_directory


def get_face_encoding(face_image):
    """
    Generate a simple encoding for a face image using histogram and resize.
    This is a simplified approach that works without dlib.
    
    Args:
        face_image: OpenCV image of a face (BGR format)
        
    Returns:
        numpy array: Face encoding vector
    """
    # Resize to standard size
    face_resized = cv2.resize(face_image, (128, 128))
    
    # Convert to grayscale
    gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
    
    # Use Local Binary Pattern Histogram for encoding
    # This provides a 256-dimensional feature vector
    lbp = cv2.calcHist([gray], [0], None, [256], [0, 256])
    lbp = lbp.flatten()
    lbp = lbp / (lbp.sum() + 1e-7)  # Normalize
    
    # Also add resized image as features
    gray_small = cv2.resize(gray, (32, 32)).flatten()
    gray_small = gray_small / 255.0  # Normalize to 0-1
    
    # Combine features
    encoding = np.concatenate([lbp, gray_small])
    
    return encoding


def encode_faces():
    """
    Generate face encodings for all registered users.
    
    Returns:
        tuple: (success: bool, message: str, encoding_count: int)
    """
    # Ensure directories exist
    ensure_directory(ENCODINGS_DIR)
    
    if not os.path.exists(FACES_DIR):
        return False, "Faces directory not found", 0
    
    known_encodings = []
    known_ids = []
    known_names = []
    
    # Get user directories
    user_dirs = [d for d in os.listdir(FACES_DIR) 
                 if os.path.isdir(os.path.join(FACES_DIR, d))]
    
    if not user_dirs:
        return False, "No registered users found", 0
    
    print(f"[INFO] Processing {len(user_dirs)} users...")
    total_encoded = 0
    
    for user_id in user_dirs:
        user_path = os.path.join(FACES_DIR, user_id)
        
        # Get all image files
        image_files = [f for f in os.listdir(user_path) 
                      if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        if not image_files:
            print(f"[WARNING] No images found for user {user_id}")
            continue
        
        # Try to get user name from database
        try:
            from database.db_handler import get_user
            user_data = get_user(user_id)
            name = user_data['name'] if user_data else user_id
        except:
            name = user_id  # Fallback to user_id if database unavailable
        
        print(f"[INFO] Processing user: {name} (ID: {user_id})")
        
        for image_file in image_files:
            image_path = os.path.join(user_path, image_file)
            
            try:
                # Load image
                image = cv2.imread(image_path)
                
                if image is None:
                    print(f"[WARNING] Could not load {image_file}")
                    continue
                
                # Generate encoding
                encoding = get_face_encoding(image)
                
                known_encodings.append(encoding)
                known_ids.append(user_id)
                known_names.append(name)
                total_encoded += 1
                    
            except Exception as e:
                print(f"[ERROR] Failed to process {image_file}: {str(e)}")
                continue
    
    if total_encoded == 0:
        return False, "No faces could be encoded", 0
    
    # Save encodings to file
    encoding_data = {
        'encodings': known_encodings,
        'ids': known_ids,
        'names': known_names
    }
    
    with open(ENCODINGS_FILE, 'wb') as f:
        pickle.dump(encoding_data, f)
    
    message = f"Successfully encoded {total_encoded} faces from {len(user_dirs)} users"
    print(f"[INFO] {message}")
    print(f"[INFO] Encodings saved to {ENCODINGS_FILE}")
    
    return True, message, total_encoded


def load_encodings():
    """
    Load pre-computed face encodings from file.
    
    Returns:
        dict: Dictionary containing 'encodings', 'ids', and 'names' lists
    """
    if not os.path.exists(ENCODINGS_FILE):
        print("[WARNING] Encodings file not found. Train the system first.")
        return {'encodings': [], 'ids': [], 'names': []}
    
    try:
        with open(ENCODINGS_FILE, 'rb') as f:
            data = pickle.load(f)
        
        print(f"[INFO] Loaded {len(data['encodings'])} face encodings")
        return data
    
    except Exception as e:
        print(f"[ERROR] Failed to load encodings: {str(e)}")
        return {'encodings': [], 'ids': [], 'names': []}


def save_encodings(encoding_data):
    """
    Save encoding data to file.
    """
    ensure_directory(ENCODINGS_DIR)
    
    try:
        with open(ENCODINGS_FILE, 'wb') as f:
            pickle.dump(encoding_data, f)
        return True
    except Exception as e:
        print(f"[ERROR] Failed to save encodings: {str(e)}")
        return False


def get_encoding_stats():
    """
    Get statistics about stored encodings.
    """
    data = load_encodings()
    
    unique_users = set(data['ids'])
    
    return {
        'total_encodings': len(data['encodings']),
        'unique_users': len(unique_users),
        'user_ids': list(unique_users)
    }


def compare_faces(encoding1, encoding2, threshold=0.65):
    """
    Compare two face encodings using cosine similarity.
    
    Args:
        encoding1: First face encoding
        encoding2: Second face encoding
        threshold: Similarity threshold (higher = more strict)
        
    Returns:
        tuple: (is_match: bool, similarity: float)
    """
    # Cosine similarity
    dot_product = np.dot(encoding1, encoding2)
    norm1 = np.linalg.norm(encoding1)
    norm2 = np.linalg.norm(encoding2)
    
    similarity = dot_product / (norm1 * norm2 + 1e-7)
    
    return similarity >= threshold, similarity


# For standalone testing
if __name__ == '__main__':
    print("Face Encoding Module")
    print("=" * 40)
    
    choice = input("Enter 'e' to encode, 'l' to load, 's' for stats: ").strip().lower()
    
    if choice == 'e':
        success, message, count = encode_faces()
        print(f"\nResult: {message}")
    elif choice == 'l':
        data = load_encodings()
        print(f"\nLoaded {len(data['encodings'])} encodings")
    elif choice == 's':
        stats = get_encoding_stats()
        print(f"\nStats: {stats}")
    else:
        print("Invalid choice")
