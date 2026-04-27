from flask import render_template, jsonify
from flask_login import login_required, current_user
from app.dashboard import dashboard
from app.models import Workout
from app.notifications.engine import get_notifications
from datetime import datetime, timedelta
from sqlalchemy import func
from collections import defaultdict
import json


@dashboard.route('/')
@login_required
def index():
    # ── Base Stats ──
    total_workouts = current_user.workouts.count()
    total_calories = int(current_user.workouts.with_entities(
        func.sum(Workout.calories)).scalar() or 0)

    week_ago = datetime.utcnow().date() - timedelta(days=7)
    week_workouts = current_user.workouts.filter(Workout.date >= week_ago).count()
    week_calories = int(current_user.workouts.filter(Workout.date >= week_ago).with_entities(
        func.sum(Workout.calories)).scalar() or 0)

    recent = current_user.workouts.order_by(Workout.date.desc()).limit(5).all()

    # ── Chart Data ──
    category_data  = _category_breakdown(current_user)
    calories_chart = _calories_last30(current_user)

    # ── Streak ──
    streak = _compute_streak(current_user)

    # ── Notifications ──
    notifications = get_notifications(current_user)

    # ── Advanced Analytics: Personal Records ──
    personal_records = _personal_records(current_user)

    # ── Advanced Analytics: Weekly vs Monthly ──
    weekly_monthly = _weekly_monthly_comparison(current_user)

    # ── Achievements preview ──
    from app.achievements.engine import check_and_unlock, get_all_with_status
    check_and_unlock(current_user)
    all_achievements = get_all_with_status(current_user)
    unlocked = [a for a in all_achievements if a['unlocked']]

    return render_template('dashboard/index.html',
                           total_workouts=total_workouts,
                           total_calories=total_calories,
                           week_workouts=week_workouts,
                           week_calories=week_calories,
                           recent=recent,
                           category_data=json.dumps(category_data),
                           calories_chart=json.dumps(calories_chart),
                           streak=streak,
                           notifications=notifications,
                           personal_records=personal_records[:5],
                           weekly_monthly=json.dumps(weekly_monthly),
                           unlocked_achievements=unlocked[:4])


@dashboard.route('/api/chart-data')
@login_required
def chart_data():
    return jsonify({
        'calories': _calories_last30(current_user),
        'categories': _category_breakdown(current_user),
        'weekly_monthly': _weekly_monthly_comparison(current_user),
    })


# ── Analytics Helpers ────────────────────────────────────────────────────────

def _category_breakdown(user):
    rows = user.workouts.with_entities(
        Workout.category, func.count(Workout.id)
    ).group_by(Workout.category).all()
    return {'labels': [r[0].capitalize() for r in rows],
            'values': [r[1] for r in rows]}


def _calories_last30(user):
    end = datetime.utcnow().date()
    start = end - timedelta(days=29)
    rows = user.workouts.filter(
        Workout.date >= start, Workout.date <= end
    ).with_entities(
        Workout.date, func.sum(Workout.calories)
    ).group_by(Workout.date).order_by(Workout.date).all()
    date_map = {r[0]: int(r[1]) for r in rows}
    labels, values = [], []
    for i in range(30):
        d = start + timedelta(days=i)
        labels.append(d.strftime('%b %d'))
        values.append(date_map.get(d, 0))
    return {'labels': labels, 'values': values}


def _compute_streak(user):
    dates = set(w.date for w in user.workouts.all())
    streak = 0
    day = datetime.utcnow().date()
    while day in dates:
        streak += 1
        day -= timedelta(days=1)
    return streak


def _personal_records(user):
    """Best weight per exercise."""
    ex_best = defaultdict(lambda: {'weight': 0, 'volume': 0, 'date': None})
    for w in user.workouts.all():
        ex = w.exercise
        if w.weight_kg and w.weight_kg > ex_best[ex]['weight']:
            ex_best[ex]['weight'] = w.weight_kg
            ex_best[ex]['date'] = w.date
        if w.volume > ex_best[ex]['volume']:
            ex_best[ex]['volume'] = w.volume
    prs = [{'exercise': k, **v} for k, v in ex_best.items() if v['volume'] > 0]
    return sorted(prs, key=lambda x: x['volume'], reverse=True)


def _weekly_monthly_comparison(user):
    """Last 8 weeks of workout counts and calories for bar chart."""
    now = datetime.utcnow().date()
    labels, counts, calories_list = [], [], []
    for i in range(7, -1, -1):
        week_start = now - timedelta(days=now.weekday()) - timedelta(weeks=i)
        week_end   = week_start + timedelta(days=6)
        wks = user.workouts.filter(
            Workout.date >= week_start, Workout.date <= week_end
        )
        labels.append(f'W{8 - i}')
        counts.append(wks.count())
        calories_list.append(int(wks.with_entities(func.sum(Workout.calories)).scalar() or 0))
    return {'labels': labels, 'counts': counts, 'calories': calories_list}
