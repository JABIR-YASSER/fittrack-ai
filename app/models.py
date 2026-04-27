from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    # Profile fields
    weight = db.Column(db.Float, nullable=True)
    height = db.Column(db.Float, nullable=True)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    goal = db.Column(db.String(50), default='stay_fit')
    fitness_level = db.Column(db.String(20), default='beginner')

    # v2: avatar
    avatar_path = db.Column(db.String(256), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    workouts = db.relationship('Workout', backref='user', lazy='dynamic',
                               cascade='all, delete-orphan')
    user_achievements = db.relationship('UserAchievement', backref='user',
                                        lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def bmi(self):
        if self.weight and self.height:
            h_m = self.height / 100
            return round(self.weight / (h_m ** 2), 1)
        return None

    @property
    def bmi_category(self):
        bmi = self.bmi
        if bmi is None:
            return 'N/A'
        if bmi < 18.5:
            return 'Underweight'
        elif bmi < 25:
            return 'Normal'
        elif bmi < 30:
            return 'Overweight'
        return 'Obese'

    @property
    def unlocked_achievements(self):
        return [ua.achievement for ua in self.user_achievements.all()]

    def __repr__(self):
        return f'<User {self.username}>'


class Workout(db.Model):
    __tablename__ = 'workouts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    exercise = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False, default='strength')
    muscle_group = db.Column(db.String(50), nullable=True)

    sets = db.Column(db.Integer, nullable=True)
    reps = db.Column(db.Integer, nullable=True)
    weight_kg = db.Column(db.Float, nullable=True)
    duration_min = db.Column(db.Integer, nullable=True)
    calories = db.Column(db.Integer, nullable=False, default=0)

    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    notes = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def volume(self):
        if self.sets and self.reps and self.weight_kg:
            return self.sets * self.reps * self.weight_kg
        return 0

    def to_dict(self):
        return {
            'id': self.id,
            'exercise': self.exercise,
            'category': self.category,
            'muscle_group': self.muscle_group,
            'sets': self.sets,
            'reps': self.reps,
            'weight_kg': self.weight_kg,
            'duration_min': self.duration_min,
            'calories': self.calories,
            'date': self.date.isoformat() if self.date else None,
            'notes': self.notes,
            'volume': self.volume,
        }

    def __repr__(self):
        return f'<Workout {self.exercise} on {self.date}>'


# ── v2: Achievements ───────────────────────────────────────────────────────

ACHIEVEMENT_DEFINITIONS = [
    {
        'slug': 'first_workout',
        'name': 'First Steps',
        'description': 'Complete your first workout',
        'icon': '🏁',
        'color': 'green',
        'condition': lambda u: u.workouts.count() >= 1,
    },
    {
        'slug': 'ten_workouts',
        'name': 'Getting Serious',
        'description': 'Complete 10 workouts',
        'icon': '💪',
        'color': 'purple',
        'condition': lambda u: u.workouts.count() >= 10,
    },
    {
        'slug': 'fifty_workouts',
        'name': 'Iron Will',
        'description': 'Complete 50 workouts',
        'icon': '🏋️',
        'color': 'orange',
        'condition': lambda u: u.workouts.count() >= 50,
    },
    {
        'slug': 'hundred_workouts',
        'name': 'Century Club',
        'description': 'Complete 100 workouts',
        'icon': '💎',
        'color': 'cyan',
        'condition': lambda u: u.workouts.count() >= 100,
    },
    {
        'slug': 'calories_1000',
        'name': 'Calorie Crusher',
        'description': 'Burn 1,000 total calories',
        'icon': '🔥',
        'color': 'orange',
        'condition': lambda u: _total_calories(u) >= 1000,
    },
    {
        'slug': 'calories_5000',
        'name': 'Inferno',
        'description': 'Burn 5,000 total calories',
        'icon': '⚡',
        'color': 'red',
        'condition': lambda u: _total_calories(u) >= 5000,
    },
    {
        'slug': 'streak_7',
        'name': 'Week Warrior',
        'description': 'Train 7 days in a row',
        'icon': '🗓️',
        'color': 'green',
        'condition': lambda u: _compute_streak(u) >= 7,
    },
    {
        'slug': 'streak_30',
        'name': 'Monthly Champion',
        'description': 'Train 30 days in a row',
        'icon': '🏆',
        'color': 'yellow',
        'condition': lambda u: _compute_streak(u) >= 30,
    },
    {
        'slug': 'strength_master',
        'name': 'Strength Master',
        'description': 'Log 20 strength workouts',
        'icon': '🦁',
        'color': 'purple',
        'condition': lambda u: u.workouts.filter_by(category='strength').count() >= 20,
    },
    {
        'slug': 'cardio_king',
        'name': 'Cardio King',
        'description': 'Log 20 cardio workouts',
        'icon': '🏃',
        'color': 'cyan',
        'condition': lambda u: u.workouts.filter_by(category='cardio').count() >= 20,
    },
]


def _total_calories(user):
    from sqlalchemy import func
    return user.workouts.with_entities(func.sum(Workout.calories)).scalar() or 0


def _compute_streak(user):
    from datetime import timedelta
    dates = set(w.date for w in user.workouts.all())
    streak = 0
    day = datetime.utcnow().date()
    while day in dates:
        streak += 1
        day -= timedelta(days=1)
    return streak


class Achievement(db.Model):
    __tablename__ = 'achievements'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200))
    icon = db.Column(db.String(10))
    color = db.Column(db.String(20), default='purple')

    user_achievements = db.relationship('UserAchievement', backref='achievement',
                                        lazy='dynamic')

    def __repr__(self):
        return f'<Achievement {self.slug}>'


class UserAchievement(db.Model):
    __tablename__ = 'user_achievements'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievements.id'), nullable=False)
    unlocked_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'achievement_id'),)
