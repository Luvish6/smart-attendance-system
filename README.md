# Smart Attendance System - Face Recognition

A camera-based attendance system using face recognition for automated attendance marking.

## Features

- **Face Registration**: Register new users with face capture
- **Face Recognition**: Real-time face detection and recognition
- **Automatic Attendance**: Mark attendance when a face is recognized
- **Duplicate Prevention**: Only one attendance per person per day
- **Unknown Face Detection**: Display "Unknown" for unregistered faces
- **Web Interface**: Clean Flask-based dashboard

## Tech Stack

- Python 3.8+
- OpenCV - Camera handling and face detection
- face_recognition - Face recognition library
- Flask - Web framework
- SQLite - Database

## Project Structure

```
smart attendence system/
├── app.py                  # Main Flask application
├── config.py               # Configuration settings
├── requirements.txt        # Python dependencies
├── database/
│   └── db_handler.py       # Database operations
├── modules/
│   ├── face_register.py    # Face capture & registration
│   ├── face_encoder.py     # Face encoding generation
│   └── face_recognizer.py  # Live recognition & attendance
├── templates/              # HTML templates
├── static/css/             # Stylesheets
├── data/
│   ├── faces/              # Stored face images
│   ├── encodings/          # Face encodings
│   └── attendance.db       # SQLite database
└── utils/
    └── helpers.py          # Utility functions
```

## Setup Instructions

### Prerequisites

1. Python 3.8 or higher
2. Webcam/Camera
3. Visual C++ Build Tools (for dlib on Windows)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/smart-attendance-system.git
   cd smart-attendance-system
   ```

2. **Create virtual environment (recommended)**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open browser**
   - Navigate to `http://127.0.0.1:5000`

## Usage

### 1. Register a New User
- Go to **Register** page
- Enter User ID and Name
- Click **Start Camera** to begin face capture
- System captures multiple face images automatically

### 2. Train the System
- After registration, click **Train System** on dashboard
- This generates face encodings for recognition

### 3. Mark Attendance
- Click **Start Attendance** on dashboard
- Face the camera
- Recognized faces will be marked automatically
- Attendance appears in the logs

### 4. View Attendance
- Go to **Attendance** page
- Filter by date to view records
- Export as needed

## Configuration

Edit `config.py` to customize:
- Recognition tolerance (accuracy threshold)
- Camera index
- Database path

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Camera not detected | Check camera connection, try different camera index |
| face_recognition install fails | Install Visual C++ Build Tools first |
| Low recognition accuracy | Register more face images, adjust tolerance |

## License

This project is for educational purposes.

## Author

[Your Name] - College Project 2026
