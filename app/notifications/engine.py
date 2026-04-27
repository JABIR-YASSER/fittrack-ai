"""
Notifications Engine — FitTrack AI
===================================
Detects inactivity and overtraining, returns structured notification dicts.
Called from dashboard to inject into template context.
"""
from datetime import datetime, timedelta
from app.models import Workout


def get_notifications(user):
    """
    Returns a list of notification dicts:
    { 'type': 'warning'|'info'|'danger', 'title': str, 'message': str, 'icon': str }
    """
    notifications = []
    now = datetime.utcnow().date()
    workouts = user.workouts.order_by(Workout.date.desc()).all()

    if not workouts:
        notifications.append({
            'type': 'info',
            'title': 'Welcome!',
            'message': 'Log your first workout to start tracking progress.',
            'icon': '👋',
        })
        return notifications

    last_date = max(w.date for w in workouts)
    days_since = (now - last_date).days

    # Inactivity
    if days_since >= 7:
        notifications.append({
            'type': 'danger',
            'title': 'Long Break Alert',
            'message': f"You haven't trained in {days_since} days. Time to get back on track!",
            'icon': '😴',
        })
    elif days_since >= 5:
        notifications.append({
            'type': 'warning',
            'title': 'Inactivity Warning',
            'message': f"{days_since} days without a workout. Don't break your momentum!",
            'icon': '⚠️',
        })

    # Overtraining
    last_3 = now - timedelta(days=3)
    recent = sum(1 for w in workouts if w.date >= last_3)
    if recent >= 6:
        notifications.append({
            'type': 'warning',
            'title': 'Overtraining Risk',
            'message': f'{recent} sessions in 3 days detected. Consider a rest day for recovery.',
            'icon': '🔴',
        })

    # Positive streak notification
    streak = _streak(workouts, now)
    if streak >= 3:
        notifications.append({
            'type': 'info',
            'title': f'{streak}-Day Streak! 🔥',
            'message': 'Keep it up — consistency is the key to results!',
            'icon': '⚡',
        })

    return notifications


def _streak(workouts, now):
    dates = set(w.date for w in workouts)
    streak = 0
    day = now
    while day in dates:
        streak += 1
        day -= timedelta(days=1)
    return streak
