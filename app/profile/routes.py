import os
from flask import render_template, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from app.profile import profile
from app import db
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, FloatField, IntegerField, SelectField, SubmitField
from wtforms.validators import Optional, NumberRange
from werkzeug.utils import secure_filename
from PIL import Image

GOALS = [
    ('lose_weight', '🔥 Lose Weight'),
    ('build_muscle', '💪 Build Muscle'),
    ('stay_fit', '🏃 Stay Fit'),
    ('endurance', '⚡ Improve Endurance'),
]

LEVELS = [
    ('beginner', 'Beginner'),
    ('intermediate', 'Intermediate'),
    ('advanced', 'Advanced'),
]

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_SIZE_PX = 400  # resize avatar to this square


class ProfileForm(FlaskForm):
    weight = FloatField('Weight (kg)', validators=[Optional(), NumberRange(min=20, max=300)])
    height = FloatField('Height (cm)', validators=[Optional(), NumberRange(min=50, max=250)])
    age = IntegerField('Age', validators=[Optional(), NumberRange(min=10, max=120)])
    gender = SelectField('Gender', choices=[('', 'Prefer not to say'),
                                             ('male', 'Male'), ('female', 'Female'),
                                             ('other', 'Other')], validators=[Optional()])
    goal = SelectField('Fitness Goal', choices=GOALS)
    fitness_level = SelectField('Fitness Level', choices=LEVELS)
    avatar = FileField('Profile Picture', validators=[
        FileAllowed(list(ALLOWED_EXTENSIONS), 'Images only (PNG, JPG, WEBP, GIF)')
    ])
    submit = SubmitField('Save Profile')


@profile.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        # Handle avatar upload
        if form.avatar.data:
            avatar_path = _save_avatar(form.avatar.data)
            if avatar_path:
                current_user.avatar_path = avatar_path

        current_user.weight       = form.weight.data
        current_user.height       = form.height.data
        current_user.age          = form.age.data
        current_user.gender       = form.gender.data or None
        current_user.goal         = form.goal.data
        current_user.fitness_level= form.fitness_level.data
        db.session.commit()
        flash('Profile updated! ✅', 'success')
        return redirect(url_for('profile.index'))

    from app.models import Workout
    from sqlalchemy import func
    stats = {
        'total_workouts': current_user.workouts.count(),
        'total_calories': int(current_user.workouts.with_entities(
            func.sum(Workout.calories)).scalar() or 0),
        'fav_exercise': _fav_exercise(current_user),
    }

    from app.achievements.engine import get_all_with_status
    all_achievements = get_all_with_status(current_user)

    return render_template('profile/index.html', form=form, stats=stats,
                           goals=GOALS, achievements=all_achievements)


@profile.route('/delete-avatar', methods=['POST'])
@login_required
def delete_avatar():
    if current_user.avatar_path:
        try:
            full = os.path.join(current_app.root_path, 'static', current_user.avatar_path)
            if os.path.exists(full):
                os.remove(full)
        except Exception:
            pass
        current_user.avatar_path = None
        db.session.commit()
        flash('Avatar removed.', 'info')
    return redirect(url_for('profile.index'))


# ── Helpers ──────────────────────────────────────────────────────────────────

def _save_avatar(file_storage):
    """Resize and save avatar, return relative path like 'uploads/avatars/abc.webp'."""
    try:
        upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'avatars')
        os.makedirs(upload_dir, exist_ok=True)

        ext = file_storage.filename.rsplit('.', 1)[-1].lower()
        filename = secure_filename(f'avatar_{current_user.id}.{ext}')
        full_path = os.path.join(upload_dir, filename)

        img = Image.open(file_storage)
        img = img.convert('RGB')
        img.thumbnail((MAX_SIZE_PX, MAX_SIZE_PX), Image.LANCZOS)

        # Crop to square
        w, h = img.size
        m = min(w, h)
        left = (w - m) // 2
        top  = (h - m) // 2
        img = img.crop((left, top, left + m, top + m))

        img.save(full_path, 'JPEG', quality=85)
        return f'uploads/avatars/{filename}'
    except Exception as e:
        return None


def _fav_exercise(user):
    from app.models import Workout
    from sqlalchemy import func
    row = user.workouts.with_entities(
        Workout.exercise, func.count(Workout.id).label('cnt')
    ).group_by(Workout.exercise).order_by(func.count(Workout.id).desc()).first()
    return row[0] if row else 'N/A'
