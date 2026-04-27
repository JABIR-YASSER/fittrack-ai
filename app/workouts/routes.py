from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.workouts import workouts
from app import db
from app.models import Workout
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, FloatField, TextAreaField, DateField, SelectField, SubmitField
from wtforms.validators import DataRequired, Optional, NumberRange
from datetime import date


CATEGORIES = [('strength', 'Strength'), ('cardio', 'Cardio'),
              ('flexibility', 'Flexibility'), ('hiit', 'HIIT')]

MUSCLE_GROUPS = [('', 'Select muscle group'),
                 ('chest', 'Chest'), ('back', 'Back'), ('legs', 'Legs'),
                 ('arms', 'Arms'), ('shoulders', 'Shoulders'),
                 ('core', 'Core'), ('full_body', 'Full Body')]

EXERCISE_SUGGESTIONS = {
    'strength': ['Bench Press', 'Squat', 'Deadlift', 'Pull-Up', 'Overhead Press',
                 'Barbell Row', 'Dumbbell Curl', 'Tricep Dip', 'Leg Press', 'Lat Pulldown'],
    'cardio': ['Running', 'Cycling', 'Jump Rope', 'Swimming', 'Rowing', 'Elliptical',
               'Stair Climbing', 'Walking', 'Box Step', 'Battle Ropes'],
    'flexibility': ['Yoga Flow', 'Hamstring Stretch', 'Hip Flexor Stretch',
                    'Shoulder Mobility', 'Cat-Cow', 'Pigeon Pose', 'Child\'s Pose'],
    'hiit': ['Burpees', 'Mountain Climbers', 'Jumping Jacks', 'High Knees',
             'Box Jumps', 'Kettlebell Swings', 'Sprint Intervals', 'Tabata Squats']
}


class WorkoutForm(FlaskForm):
    exercise = StringField('Exercise Name', validators=[DataRequired()])
    category = SelectField('Category', choices=CATEGORIES, validators=[DataRequired()])
    muscle_group = SelectField('Muscle Group', choices=MUSCLE_GROUPS, validators=[Optional()])
    sets = IntegerField('Sets', validators=[Optional(), NumberRange(min=1, max=100)])
    reps = IntegerField('Reps', validators=[Optional(), NumberRange(min=1, max=1000)])
    weight_kg = FloatField('Weight (kg)', validators=[Optional(), NumberRange(min=0)])
    duration_min = IntegerField('Duration (min)', validators=[Optional(), NumberRange(min=1)])
    calories = IntegerField('Calories Burned', validators=[DataRequired(), NumberRange(min=0)])
    date = DateField('Date', validators=[DataRequired()], default=date.today)
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Workout')


@workouts.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    category_filter = request.args.get('category', '')
    q = current_user.workouts.order_by(Workout.date.desc())
    if category_filter:
        q = q.filter(Workout.category == category_filter)
    pagination = q.paginate(page=page, per_page=10, error_out=False)
    return render_template('workouts/index.html',
                           workouts=pagination.items,
                           pagination=pagination,
                           category_filter=category_filter,
                           categories=CATEGORIES)


@workouts.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = WorkoutForm()
    if form.validate_on_submit():
        w = Workout(
            user_id=current_user.id,
            exercise=form.exercise.data,
            category=form.category.data,
            muscle_group=form.muscle_group.data or None,
            sets=form.sets.data,
            reps=form.reps.data,
            weight_kg=form.weight_kg.data,
            duration_min=form.duration_min.data,
            calories=form.calories.data,
            date=form.date.data,
            notes=form.notes.data
        )
        db.session.add(w)
        db.session.commit()
        flash('Workout logged successfully! 🔥', 'success')
        return redirect(url_for('workouts.index'))
    return render_template('workouts/add.html', form=form,
                           suggestions=EXERCISE_SUGGESTIONS)


@workouts.route('/edit/<int:workout_id>', methods=['GET', 'POST'])
@login_required
def edit(workout_id):
    w = Workout.query.get_or_404(workout_id)
    if w.user_id != current_user.id:
        abort(403)
    form = WorkoutForm(obj=w)
    if form.validate_on_submit():
        form.populate_obj(w)
        db.session.commit()
        flash('Workout updated!', 'success')
        return redirect(url_for('workouts.index'))
    return render_template('workouts/edit.html', form=form, workout=w,
                           suggestions=EXERCISE_SUGGESTIONS)


@workouts.route('/delete/<int:workout_id>', methods=['POST'])
@login_required
def delete(workout_id):
    w = Workout.query.get_or_404(workout_id)
    if w.user_id != current_user.id:
        abort(403)
    db.session.delete(w)
    db.session.commit()
    flash('Workout deleted.', 'info')
    return redirect(url_for('workouts.index'))
