# AI-Based Exam Cheating Pattern Detection System

A beginner-friendly, full-stack application that uses a webcam to monitor students during exams and identifies suspicious cheating patterns using AI.

## 🚀 Features
- **Real-time Monitoring**: Detects faces, eyes, and head movements.
- **Cheating Classification**: Detects multiple faces, no face detected, or looking away.
- **Modern Dashboard**: A clean, responsive dark-themed UI for control and feedback.
- **Activity Logs**: Automatically logs suspicious events with timestamps for later review.

## 📁 Project Structure
```
ai xam detection/
├── backend/
│   ├── app.py           # Flask API Server
│   ├── detector.py      # AI / OpenCV Logic
│   ├── monitor.py       # Monitoring Session Manager
│   ├── logs/            # CSV Activity Logs
│   └── requirements.txt # Python Dependencies
├── frontend/
│   ├── index.html       # Dashboard UI
│   ├── css/style.css    # Modern Styling
│   └── js/app.js        # Frontend Logic
└── README.md            # Setup Guide
```

## 🛠️ Setup Instructions

### 1. Prerequisites
- Python 3.8 or higher installed.
- A functional webcam.

### 2. Installation
Open your terminal and navigate to the project directory:

```bash
cd "d:\ai xam detection\backend"
pip install -r requirements.txt
```

### 3. Running the Project
Stay in the `backend` folder and run:

```bash
python app.py
```

### 4. Accessing the Dashboard
Open your web browser and go to:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

## 🧪 How it Works
1. **Face Detection**: Uses Haar Cascades to count faces in the frame.
2. **Eye Tracking**: Specifically looks for eyes within the face region. If eyes aren't detected for several frames, it marks "Looking Away".
3. **Head Pose**: Estimates head direction based on the center point of the detected face.
4. **Logging**: All "Suspicious" or "Cheating" events are saved to `backend/logs/exam_logs.csv`.

## ⚠️ Notes
- Ensure your webcam is not being used by Zoom, Teams, or any other app.
- Proper lighting improves detection accuracy.
- This is a rule-based system designed for educational and project purposes.

---
*Developed as a student-level project for automated exam proctoring.*
