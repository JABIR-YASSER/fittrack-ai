"""
desktop.py — Launch FitTrack AI as a standalone desktop app.
Uses FlaskWebGui + Waitress to open the app in a Chrome/Edge app-mode window
(no address bar, no tabs — looks like a real native app).
"""
import sys
import os

# ── Resolve base path (works both as .py and as bundled .exe) ──
if getattr(sys, 'frozen', False):
    # Running inside a PyInstaller bundle
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Point Flask to the correct template and static folders
template_folder = os.path.join(BASE_DIR, 'app', 'templates')
static_folder   = os.path.join(BASE_DIR, 'app', 'static')

# Keep the SQLite DB next to the .exe (not inside the temp bundle)
EXE_DIR = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__)
db_path = os.path.join(EXE_DIR, 'fitness_tracker.db')
os.environ.setdefault('DATABASE_URL', f'sqlite:///{db_path}')

from flaskwebgui import FlaskUI
from app import create_app

flask_app = create_app()
flask_app.config['DEBUG'] = False
flask_app.template_folder = template_folder
flask_app.static_folder   = static_folder


if __name__ == '__main__':
    FlaskUI(
        app=flask_app,
        server="flask",
        width=1280,
        height=860,
        port=5000,
    ).run()

