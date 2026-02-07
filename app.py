"""
Smart Attendance System - Flask Web Application

Main entry point for the face recognition attendance system.
Provides web interface with role-based access control.

Roles:
- Admin: Full access to registration, training, users, attendance
- Student: Access to attendance camera only

Author: Smart Attendance System
"""

from flask import Flask, render_template, request, jsonify, Response, redirect, url_for, flash, session
import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import SECRET_KEY, DEBUG, HOST, PORT, FACES_DIR, DATA_DIR
from database.db_handler import (
    init_db, add_user, get_all_users, get_user,
    get_today_attendance, get_attendance_records, get_attendance_count,
    verify_login, add_app_user, get_all_app_users
)
from modules.face_encoder import encode_faces, get_encoding_stats
from modules.face_recognizer import generate_frames, release_camera
from utils.helpers import (
    ensure_directory, get_current_date, 
    validate_user_id, validate_name, count_files_in_directory
)
from auth import (
    login_user, logout_user, is_logged_in, get_current_user,
    is_admin, login_required, admin_required, student_required
)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = SECRET_KEY

# Ensure required directories exist
ensure_directory(DATA_DIR)
ensure_directory(FACES_DIR)

# Initialize database on startup
init_db()


# =============================================================================
# Context Processor - Make auth info available in all templates
# =============================================================================

@app.context_processor
def inject_user():
    """Make current user info available in all templates."""
    return {
        'current_user': get_current_user(),
        'is_logged_in': is_logged_in(),
        'is_admin': is_admin()
    }


# =============================================================================
# ROUTES - Authentication
# =============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if is_logged_in():
        if is_admin():
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('student_dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return redirect(url_for('login'))
        
        user = verify_login(username, password)
        
        if user:
            login_user(username, user)
            flash(f'Welcome, {user["name"]}!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            return redirect(url_for('login'))
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout and redirect to login page."""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


# =============================================================================
# ROUTES - Student Dashboard (Attendance Only)
# =============================================================================

@app.route('/')
@login_required
def index():
    """Redirect to appropriate dashboard."""
    if is_admin():
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('student_dashboard'))


@app.route('/student')
@login_required
def student_dashboard():
    """Student dashboard - Mark attendance."""
    return render_template('student_dashboard.html')


@app.route('/student/attendance')
@login_required
def student_attendance():
    """Student attendance marking page with camera."""
    return render_template('recognize.html')


# =============================================================================
# ROUTES - Admin Dashboard
# =============================================================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard with system overview."""
    today_count = get_attendance_count()
    total_users = len(get_all_users())
    
    try:
        encoding_stats = get_encoding_stats()
        trained_users = encoding_stats['unique_users']
    except:
        trained_users = 0
    
    return render_template('admin_dashboard.html',
                         today_count=today_count,
                         total_users=total_users,
                         trained_users=trained_users,
                         current_date=get_current_date())


@app.route('/admin/register', methods=['GET', 'POST'])
@admin_required
def register():
    """Admin - User registration page."""
    if request.method == 'POST':
        user_id = request.form.get('user_id', '').strip()
        name = request.form.get('name', '').strip()
        
        valid_id, id_msg = validate_user_id(user_id)
        valid_name, name_msg = validate_name(name)
        
        if not valid_id:
            flash(id_msg, 'error')
            return redirect(url_for('register'))
        
        if not valid_name:
            flash(name_msg, 'error')
            return redirect(url_for('register'))
        
        if get_user(user_id):
            flash(f'User ID "{user_id}" already exists!', 'error')
            return redirect(url_for('register'))
        
        success = add_user(user_id, name)
        
        if success:
            flash(f'User "{name}" registered successfully! Now capture face images.', 'success')
            return redirect(url_for('capture_face', user_id=user_id))
        else:
            flash('Failed to register user. Please try again.', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')


@app.route('/admin/capture/<user_id>')
@admin_required
def capture_face(user_id):
    """Admin - Face capture page for a specific user."""
    user = get_user(user_id)
    
    if not user:
        flash('User not found!', 'error')
        return redirect(url_for('register'))
    
    user_face_dir = os.path.join(FACES_DIR, user_id)
    image_count = count_files_in_directory(user_face_dir, '.jpg')
    
    return render_template('capture.html', user=user, image_count=image_count)


@app.route('/admin/attendance')
@admin_required
def attendance():
    """Admin - View attendance records."""
    date_filter = request.args.get('date', None)
    
    if date_filter:
        records = get_attendance_records(date_filter)
    else:
        records = get_attendance_records()
    
    return render_template('attendance.html', 
                         records=records, 
                         selected_date=date_filter,
                         current_date=get_current_date())


@app.route('/admin/users')
@admin_required
def users():
    """Admin - View all registered face users."""
    all_users = get_all_users()
    
    for user in all_users:
        user_face_dir = os.path.join(FACES_DIR, user['user_id'])
        user['image_count'] = count_files_in_directory(user_face_dir, '.jpg')
    
    return render_template('users.html', users=all_users)


@app.route('/admin/app-users')
@admin_required
def app_users():
    """Admin - Manage app login users."""
    all_app_users = get_all_app_users()
    return render_template('app_users.html', users=all_app_users)


@app.route('/admin/app-users/add', methods=['POST'])
@admin_required
def add_app_user_route():
    """Admin - Add new app user."""
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    name = request.form.get('name', '').strip()
    role = request.form.get('role', 'student')
    
    if not username or not password or not name:
        flash('All fields are required.', 'error')
        return redirect(url_for('app_users'))
    
    if role not in ['admin', 'student']:
        role = 'student'
    
    success = add_app_user(username, password, role, name)
    
    if success:
        flash(f'User "{username}" added successfully.', 'success')
    else:
        flash(f'Username "{username}" already exists.', 'error')
    
    return redirect(url_for('app_users'))


@app.route('/admin/recognize')
@admin_required
def recognize():
    """Admin - Live face recognition page."""
    return render_template('recognize.html')


# =============================================================================
# ROUTES - API Endpoints
# =============================================================================

@app.route('/video_feed')
@login_required
def video_feed():
    """Video streaming route for live face recognition."""
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@app.route('/api/train', methods=['POST'])
@admin_required
def train_system():
    """API - Train/encode all faces (admin only)."""
    try:
        success, message, count = encode_faces()
        
        if success:
            return jsonify({'success': True, 'message': message, 'count': count})
        else:
            return jsonify({'success': False, 'message': message}), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/upload_face', methods=['POST'])
@admin_required
def upload_face():
    """API - Upload a face image from browser (admin only)."""
    import cv2
    import numpy as np
    
    user_id = request.form.get('user_id')
    
    if not user_id:
        return jsonify({'success': False, 'message': 'User ID required'}), 400
    
    user = get_user(user_id)
    if not user:
        return jsonify({'success': False, 'message': 'User not found'}), 404
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No image provided'}), 400
    
    image_file = request.files['image']
    image_bytes = image_file.read()
    nparr = np.frombuffer(image_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if frame is None:
        return jsonify({'success': False, 'message': 'Invalid image'}), 400
    
    user_face_dir = os.path.join(FACES_DIR, user_id)
    ensure_directory(user_face_dir)
    
    existing_count = count_files_in_directory(user_face_dir, '.jpg')
    
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(50, 50))
    
    if len(faces) == 0:
        return jsonify({'success': False, 'message': 'No face detected in image'}), 400
    
    largest_face = max(faces, key=lambda f: f[2] * f[3])
    (x, y, w, h) = largest_face
    face_img = frame[y:y+h, x:x+w]
    
    filename = os.path.join(user_face_dir, f"{user_id}_{existing_count + 1}.jpg")
    cv2.imwrite(filename, face_img)
    
    return jsonify({
        'success': True,
        'message': f'Image {existing_count + 1} captured',
        'count': existing_count + 1
    })


@app.route('/api/recognize_frame', methods=['POST'])
@login_required
def recognize_frame():
    """API - Recognize faces in a frame from browser."""
    import cv2
    import numpy as np
    from modules.face_encoder import load_encodings, get_face_encoding, compare_faces
    from database.db_handler import mark_attendance as db_mark_attendance
    
    if 'frame' not in request.files:
        return jsonify({'success': False, 'message': 'No frame provided'}), 400
    
    frame_file = request.files['frame']
    frame_bytes = frame_file.read()
    nparr = np.frombuffer(frame_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if frame is None:
        return jsonify({'success': False, 'message': 'Invalid frame'}), 400
    
    known_data = load_encodings()
    
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(50, 50))
    
    results = []
    
    for (x, y, w, h) in faces:
        face_img = frame[y:y+h, x:x+w]
        face_encoding = get_face_encoding(face_img)
        
        recognized = False
        user_id = None
        name = "Unknown"
        confidence = 0
        marked = False
        
        if len(known_data['encodings']) > 0:
            best_match_idx = -1
            best_similarity = 0
            
            for i, known_encoding in enumerate(known_data['encodings']):
                is_match, similarity = compare_faces(face_encoding, known_encoding, threshold=0.6)
                if similarity > best_similarity:
                    best_similarity = similarity
                    if is_match:
                        best_match_idx = i
            
            if best_match_idx >= 0:
                recognized = True
                user_id = known_data['ids'][best_match_idx]
                name = known_data['names'][best_match_idx]
                confidence = best_similarity
                
                success, msg = db_mark_attendance(user_id, name)
                marked = success
        
        results.append({
            'location': [int(x), int(y), int(w), int(h)],
            'recognized': recognized,
            'user_id': user_id,
            'name': name,
            'confidence': float(confidence),
            'marked': marked
        })
    
    return jsonify({'success': True, 'faces': results})


@app.route('/api/get_encodings')
@login_required
def get_encodings():
    """API - Get encoding metadata."""
    from modules.face_encoder import load_encodings
    
    data = load_encodings()
    
    return jsonify({
        'success': True,
        'data': {
            'encodings': [1] * len(data['encodings']),
            'ids': data['ids'],
            'names': data['names']
        }
    })


@app.route('/api/stats')
@admin_required
def get_stats():
    """API - Get system statistics (admin only)."""
    return jsonify({
        'today_attendance': get_attendance_count(),
        'total_users': len(get_all_users()),
        'encoding_stats': get_encoding_stats()
    })


@app.route('/api/stop_camera', methods=['POST'])
@login_required
def stop_camera():
    """API - Release camera resource."""
    release_camera()
    return jsonify({'success': True, 'message': 'Camera released'})


# =============================================================================
# Error Handlers
# =============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return render_template('error.html', error_code=404, error_message='Page not found'), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors."""
    return render_template('error.html', error_code=500, error_message='Internal server error'), 500


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == '__main__':
    print("=" * 50)
    print("  Smart Attendance System")
    print("  Face Recognition Based Attendance")
    print("=" * 50)
    print(f"\n  Server: http://{HOST}:{PORT}")
    print("\n  Default Admin Login:")
    print("    Username: admin")
    print("    Password: admin123")
    print("\n  Press Ctrl+C to quit\n")
    
    app.run(host=HOST, port=PORT, debug=DEBUG, threaded=True)
