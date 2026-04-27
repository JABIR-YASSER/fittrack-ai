import os
import logging
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_jwt_extended import JWTManager
from flask_wtf.csrf import CSRFProtect
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'
jwt = JWTManager()
csrf = CSRFProtect()


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # ── Logging ───────────────────────────────────────────────────────────
    if not app.debug:
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        )
    else:
        logging.basicConfig(level=logging.DEBUG)

    logger = logging.getLogger('fittrack')
    logger.info('FitTrack AI starting up...')

    # ── Extensions ────────────────────────────────────────────────────────
    db.init_app(app)
    login_manager.init_app(app)
    jwt.init_app(app)
    csrf.init_app(app)

    # ── Blueprints ────────────────────────────────────────────────────────
    from app.auth import auth as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.dashboard import dashboard as dashboard_bp
    app.register_blueprint(dashboard_bp)

    from app.workouts import workouts as workouts_bp
    app.register_blueprint(workouts_bp, url_prefix='/workouts')

    from app.profile import profile as profile_bp
    app.register_blueprint(profile_bp, url_prefix='/profile')

    from app.ai import ai as ai_bp
    app.register_blueprint(ai_bp, url_prefix='/ai')

    from app.exports import exports as exports_bp
    app.register_blueprint(exports_bp, url_prefix='/exports')

    from app.api import api as api_bp
    csrf.exempt(api_bp)
    app.register_blueprint(api_bp, url_prefix='/api')

    from app.achievements import achievements as achievements_bp
    app.register_blueprint(achievements_bp, url_prefix='/achievements')

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(Exception)
    def all_exception_handler(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            if e.code == 404:
                return render_template('errors/404.html'), 404
            if e.code == 403:
                return render_template('errors/403.html'), 403
            # Gracefully handle CSRF or other HTTP Errors without casting to 500
            return f"HTTP Error {e.code}: {getattr(e, 'description', str(e))}", e.code
            
        logger.error(f'Unhandled Exception: {e}')
        return render_template('errors/500.html'), 500

    @app.errorhandler(500)
    def server_error(e):
        logger.error(f'Server error: {e}')
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    # ── Upload folder ─────────────────────────────────────────────────────
    upload_dir = os.path.join(app.root_path, 'static', 'uploads', 'avatars')
    os.makedirs(upload_dir, exist_ok=True)

    # ── DB + Achievement seeding ──────────────────────────────────────────
    with app.app_context():
        from sqlalchemy import text
        try:
            db.session.execute(text('ALTER TABLE users ADD COLUMN avatar_path VARCHAR(256)'))
            db.session.commit()
        except Exception:
            db.session.rollback()  # already exists
            
        db.create_all()
        try:
            from app.achievements.engine import seed_achievements
            seed_achievements()
        except Exception as ex:
            logger.warning(f'Achievement seeding skipped: {ex}')

    return app
