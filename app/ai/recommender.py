"""
AI Recommendation Engine
========================
Rule-based fitness AI that analyses user history and produces:
  1. Personalised exercise suggestions
  2. Muscle-group gap detection
  3. Progressive overload tips
  4. Recovery / overtraining warnings
  5. Goal-aligned advice cards
"""
from datetime import datetime, timedelta
from collections import defaultdict


# ── Exercise database ──────────────────────────────────────────────────────

EXERCISE_DB = {
    'lose_weight': {
        'strength': ['Kettlebell Swings', 'Goblet Squat', 'Dumbbell Complex', 'Circuit Training'],
        'cardio':   ['HIIT Running', 'Cycling Intervals', 'Jump Rope', 'Rowing'],
        'hiit':     ['Burpees', 'Mountain Climbers', 'Box Jumps', 'Tabata Squats'],
        'flexibility': ['Yoga Flow', 'Dynamic Stretching'],
    },
    'build_muscle': {
        'strength': ['Bench Press', 'Squat', 'Deadlift', 'Pull-Up', 'Overhead Press',
                     'Barbell Row', 'Dips', 'Leg Press', 'Lat Pulldown'],
        'cardio':   ['Light Cycling', 'Brisk Walking'],
        'hiit':     ['Sled Push', 'Farmers Walk'],
        'flexibility': ['Mobility Drills', 'Foam Rolling'],
    },
    'stay_fit': {
        'strength': ['Full Body Circuit', 'Bodyweight Workout', 'Resistance Band Training'],
        'cardio':   ['Running', 'Swimming', 'Cycling'],
        'hiit':     ['Jump Rope', 'Jumping Jacks', 'High Knees'],
        'flexibility': ['Yoga', 'Pilates', 'Stretching Routine'],
    },
    'endurance': {
        'cardio':   ['Long Distance Running', 'Marathon Training Runs', 'Cycling', 'Swimming'],
        'strength': ['Core Strength', 'Single-Leg Exercises', 'Hip Strengthening'],
        'hiit':     ['Tempo Runs', 'Fartlek Training'],
        'flexibility': ['Yoga for Runners', 'Hip Flexor Stretches'],
    },
}

MUSCLE_GROUPS = ['chest', 'back', 'legs', 'arms', 'shoulders', 'core']

MUSCLE_EXERCISES = {
    'chest':     ['Bench Press', 'Push-Up', 'Chest Fly', 'Incline Press'],
    'back':      ['Pull-Up', 'Barbell Row', 'Lat Pulldown', 'Seated Row'],
    'legs':      ['Squat', 'Leg Press', 'Lunges', 'Leg Curl', 'Calf Raises'],
    'arms':      ['Dumbbell Curl', 'Tricep Dip', 'Hammer Curl', 'Skull Crushers'],
    'shoulders': ['Overhead Press', 'Lateral Raise', 'Front Raise', 'Face Pull'],
    'core':      ['Plank', 'Crunches', 'Russian Twist', 'Leg Raises', 'Ab Wheel'],
}

ADVICE_CARDS = {
    'lose_weight': [
        {'icon': '🔥', 'title': 'Caloric Deficit', 'text': 'Aim for a 300–500 kcal daily deficit. Combine cardio with strength to preserve muscle mass.'},
        {'icon': '💧', 'title': 'Hydration', 'text': 'Drink at least 2.5L of water daily. Proper hydration boosts metabolism by up to 30%.'},
        {'icon': '🌙', 'title': 'Sleep & Recovery', 'text': 'Quality sleep regulates ghrelin & leptin (hunger hormones). Target 7–9 hours per night.'},
    ],
    'build_muscle': [
        {'icon': '🥩', 'title': 'Protein Intake', 'text': 'Target 1.6–2.2g of protein per kg of bodyweight daily for optimal muscle synthesis.'},
        {'icon': '⚡', 'title': 'Progressive Overload', 'text': 'Increase weight or reps by 2–5% every 1–2 weeks to keep stimulating muscle growth.'},
        {'icon': '😴', 'title': 'Rest Days', 'text': 'Muscles grow during rest. Allow 48h before re-training the same muscle group.'},
    ],
    'stay_fit': [
        {'icon': '🎯', 'title': 'Consistency', 'text': 'Train 3–4 times per week. Regularity matters more than intensity for long-term fitness.'},
        {'icon': '🌿', 'title': 'Balanced Diet', 'text': 'Eat whole foods: lean protein, complex carbs, healthy fats. Avoid ultra-processed foods.'},
        {'icon': '🧘', 'title': 'Mind-Body', 'text': 'Incorporate flexibility & mindfulness workouts to reduce stress and improve recovery.'},
    ],
    'endurance': [
        {'icon': '🏃', 'title': 'Base Building', 'text': 'Increase weekly mileage by no more than 10% per week to avoid injury.'},
        {'icon': '⚡', 'title': 'VO2 Max', 'text': 'Add interval training 1–2x/week to increase aerobic capacity and endurance pace.'},
        {'icon': '🍌', 'title': 'Carb Fueling', 'text': 'Consume 3–7g of carbs/kg bodyweight pre-training. Refuel within 30 min post-workout.'},
    ],
}


# ── Main recommendation function ───────────────────────────────────────────

def generate_recommendations(user):
    """
    Returns a dict:
    {
        'suggested_workouts': [str],
        'muscle_gaps': [str],
        'overload_tips': [{'exercise': str, 'tip': str}],
        'warnings': [str],
        'advice': [{'icon', 'title', 'text'}],
        'score': int  (0-100 fitness consistency score)
    }
    """
    from app.models import Workout

    workouts = user.workouts.order_by(Workout.date.desc()).limit(60).all()
    goal = user.goal or 'stay_fit'

    result = {
        'suggested_workouts': [],
        'muscle_gaps': [],
        'overload_tips': [],
        'warnings': [],
        'advice': ADVICE_CARDS.get(goal, ADVICE_CARDS['stay_fit']),
        'score': 0,
    }

    if not workouts:
        result['suggested_workouts'] = _starter_suggestions(user)
        result['score'] = 0
        return result

    now = datetime.utcnow().date()

    # 1. Frequency analysis — suggest based on goal
    result['suggested_workouts'] = _goal_suggestions(goal, workouts)

    # 2. Muscle-group gap detection (last 7 days)
    result['muscle_gaps'] = _muscle_gap_detection(workouts, now)

    # 3. Progressive overload tips
    result['overload_tips'] = _progressive_overload(workouts)

    # 4. Overtraining warning
    result['warnings'] = _overtraining_check(workouts, now)

    # 5. Consistency score
    result['score'] = _consistency_score(workouts, now)

    return result


# ── Sub-functions ──────────────────────────────────────────────────────────

def _starter_suggestions(user):
    goal = user.goal or 'stay_fit'
    level = user.fitness_level or 'beginner'
    db = EXERCISE_DB.get(goal, EXERCISE_DB['stay_fit'])
    suggestions = []
    if level == 'beginner':
        suggestions = db.get('cardio', [])[:2] + db.get('flexibility', [])[:2]
    elif level == 'intermediate':
        suggestions = db.get('strength', [])[:3] + db.get('cardio', [])[:2]
    else:
        suggestions = db.get('strength', [])[:4] + db.get('hiit', [])[:2]
    return suggestions[:6]


def _goal_suggestions(goal, workouts):
    recent_exercises = {w.exercise.lower() for w in workouts[:20]}
    db = EXERCISE_DB.get(goal, EXERCISE_DB['stay_fit'])
    suggestions = []
    for category, exercises in db.items():
        for ex in exercises:
            if ex.lower() not in recent_exercises:
                suggestions.append(ex)
            if len(suggestions) >= 8:
                return suggestions
    return suggestions


def _muscle_gap_detection(workouts, now):
    week_ago = now - timedelta(days=7)
    recent = [w for w in workouts if w.date >= week_ago]
    trained = {w.muscle_group for w in recent if w.muscle_group}
    gaps = []
    for mg in MUSCLE_GROUPS:
        if mg not in trained:
            exercises = MUSCLE_EXERCISES.get(mg, [])
            ex = exercises[0] if exercises else mg.title()
            gaps.append({'muscle': mg.title(), 'suggestion': ex})
    return gaps


def _progressive_overload(workouts):
    tips = []
    exercise_sessions = defaultdict(list)
    for w in workouts:
        if w.weight_kg and w.sets and w.reps:
            exercise_sessions[w.exercise].append({
                'date': w.date, 'weight': w.weight_kg,
                'volume': w.sets * w.reps * w.weight_kg
            })

    for exercise, sessions in exercise_sessions.items():
        if len(sessions) >= 3:
            sessions.sort(key=lambda x: x['date'])
            recent_vol = sessions[-1]['volume']
            older_vol = sessions[-3]['volume']
            if recent_vol <= older_vol * 1.02:  # less than 2% increase
                tips.append({
                    'exercise': exercise,
                    'tip': f'Consider adding 2.5kg or 1–2 reps to break your plateau. '
                           f'Current: {sessions[-1]["weight"]}kg × {sessions[-1].get("sets","?")}'
                })
            if len(tips) >= 4:
                break
    return tips


def _overtraining_check(workouts, now):
    warnings = []
    last_3_days = now - timedelta(days=3)
    recent_count = sum(1 for w in workouts if w.date >= last_3_days)
    if recent_count >= 5:
        warnings.append('⚠️ You\'ve trained 5+ times in the last 3 days. Consider a rest day to prevent overtraining and injury.')

    # Check if no workout in last 5 days
    if workouts:
        last_workout = max(w.date for w in workouts)
        days_off = (now - last_workout).days
        if days_off >= 5:
            warnings.append(f'💤 You haven\'t trained in {days_off} days. Consistency is key — try a light workout today!')

    return warnings


def _consistency_score(workouts, now):
    """Score out of 100: based on workout frequency in last 30 days."""
    month_ago = now - timedelta(days=30)
    month_workouts = [w for w in workouts if w.date >= month_ago]
    count = len(month_workouts)
    # Ideal: 20 sessions/month (5/week) = 100
    score = min(100, int((count / 20) * 100))
    return score
