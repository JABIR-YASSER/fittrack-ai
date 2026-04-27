<div align="center">
  <img src="https://img.icons8.com/?size=512&id=51654&format=png" alt="Logo" width="80" height="80">
  <h1 align="center">FitTrack AI v2.0 ⚡</h1>
  <p align="center">
    <strong>A Cyber-Athletic Python SaaS for Tracking, Analyzing, and Elevating your Workouts.</strong>
  </p>
  <p align="center">
    <a href="#features">Features</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#installation">Installation</a> •
    <a href="#usage">Usage</a> •
    <a href="#desktop-application">Desktop Version</a>
  </p>
</div>

<hr>

## 🚀 Overview

**FitTrack AI** is a professional-grade fitness tracker built with Python and Flask. Designed with a sleek, responsive, and dynamic "Cyber-Athletic" glassmorphism theme, it allows users to intricately log their workouts, automatically compute volume and performance trends, and intelligently unlock milestone achievements.

With v2.0, FitTrack AI implements a dedicated REST API, pure-Python Machine Learning algorithms for clustering & performance-slope predictions, and dynamic Data Exports via ReportLab!

---

## 🔥 Features

- **🔐 Secure Authentication**: Handled via `Flask-Login` (UI) and `Flask-JWT-Extended` (REST API).
- **📊 Interactive Dashboard**: Visualizes custom charts via `Chart.js`, tracking an 8-week dynamic volume & workload graph along with Personal Records (PRs).
- **🤖 Artificial Intelligence**: Employs pure-Python algorithms (K-Means Clustering & Linear Regression) to predict calorie burnout slopes and define your core tracking archetype.
- **🏆 Gamification & Achievements**: A silent, dynamic Rule Evaluator checks conditions in the background during workouts, automatically unlocking vibrant cyber-badges.
- **⚠️ Advanced Notifications**: Evaluates streaks, in-activity, and over-training (surentraînement), deploying dynamic Toasts across your dashboard.
- **📄 Pro-Grade Exports**: Export your personal 50-session summary directly to CSV or download a colored, stylized A4 **PDF ReportLab document**.
- **📷 Avatar Uploads**: Profile customization natively backed by the `Pillow` library, centering, cropping, and managing your images seamlessly.
- **🔌 Full JSON REST API**: Extensively documented REST API endpoints acting with JSON requests and Bearer headers for seamless headless integration.

---

## 🛠 Tech Stack

**Backend System**
- **Python 3.10+** (Core OS Language)
- **Flask** (Micro web framework)
- **SQLAlchemy** (Object Relational Wrapper for SQLite)
- **Waitress & FlaskWebGui** (Embedded Desktop Environment / Production Web Server)
- **PyJWT / Flask-JWT-Extended** (Token Encoding)

**Frontend Design**
- **Vanilla HTML/CSS/JS** with Custom-Tailored Cyberpunk CSS Tooling
- **Bootstrap 5.3** (Grid & Modals)
- **Bootstrap Icons** 
- **Chart.js** (Data vizualization & Data bindings)

---

## 💻 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/JABIR-YASSER/fittrack-ai.git
cd fittrack-ai
```

### 2. Set Up a Virtual Environment (Recommended)
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a root `.env` file containing your secret keys based on the existing configuration structure:
```env
# .env file
SECRET_KEY=your-super-secret-web-key
JWT_SECRET_KEY=your-super-secret-jwt-key
```

---

## 🏃 Usage (Web Version)

Start the local Flask development server in standard web application architecture:
```bash
python run.py
```
*Access FitTrack AI locally through your browser navigating to `http://127.0.0.1:5000`*.

---

## 🖥 Desktop Application (Standalone)

FitTrack AI also functions as a **standalone desktop program!** Utilizing `FlaskWebGui` and `Waitress`, you can start an isolated Chrome App mode experience directly integrated with the backend:

```bash
python desktop.py
```

### Packaging into a `.exe`
We have bundled PyInstaller configuration! Simply execute the PyInstaller script using the `.spec` layout provided:
```bash
pyinstaller --noconfirm "FitTrack AI.spec"
```
*Your self-contained executable will be generated natively into the `/dist` directory!*

---

## 🌐 API Reference

FitTrack AI features robust Bearer endpoints `/api/*`. Request a token and interact with the server remotely.

| Method | Endpoint | Return | Authentication |
|---|---|---|---|
| POST | `/api/auth/token` | Request JWT Bearer | JSON Payload (`email`, `password`) |
| GET | `/api/workouts` | Fetch all user workouts | Bearer Token Required |
| POST | `/api/workouts` | Insert new workout element | Bearer Token Required |
| PUT | `/api/workouts/<id>` | Modify existing activity | Bearer Token Required |
| GET | `/api/stats` | Analytics mapping metric | Bearer Token Required |

---

<div align="center">
  <p>Engineered maliciously for the ultimate personal training experience.</p>
</div>
