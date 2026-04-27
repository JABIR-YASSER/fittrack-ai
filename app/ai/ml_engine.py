"""
ML Engine — FitTrack AI
========================
Lightweight machine-learning analysis using pure Python / optional numpy.
Gracefully degrades if numpy is not available.

Provides:
  - K-Means clustering (3 user groups)
  - Linear trend prediction (calories)
  - Performance trend per exercise
"""
from datetime import datetime, timedelta
from collections import defaultdict
import math


# ── K-Means (pure Python) ──────────────────────────────────────────────────

def _distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _kmeans(points, k=3, iterations=50):
    if not points or len(points) < k:
        return [0] * len(points), [list(p) for p in points[:k]]

    # Initialize centroids
    centroids = [list(points[i]) for i in range(k)]
    labels = [0] * len(points)

    for _ in range(iterations):
        # Assign
        for i, p in enumerate(points):
            labels[i] = min(range(k), key=lambda c: _distance(p, centroids[c]))
        # Update centroids
        for c in range(k):
            cluster = [points[i] for i, l in enumerate(labels) if l == c]
            if cluster:
                centroids[c] = [sum(col) / len(cluster) for col in zip(*cluster)]

    return labels, centroids


# ── Linear regression (pure Python) ───────────────────────────────────────

def _linear_regression(x_vals, y_vals):
    n = len(x_vals)
    if n < 2:
        return 0, y_vals[0] if y_vals else 0
    sx   = sum(x_vals)
    sy   = sum(y_vals)
    sxy  = sum(x * y for x, y in zip(x_vals, y_vals))
    sxx  = sum(x * x for x in x_vals)
    denom = n * sxx - sx * sx
    if denom == 0:
        return 0, sy / n
    slope     = (n * sxy - sx * sy) / denom
    intercept = (sy - slope * sx) / n
    return slope, intercept


# ── Main analysis function ────────────────────────────────────────────────

def analyse_user(user):
    """
    Returns:
    {
      'cluster': int (0-2),
      'cluster_label': str,
      'cluster_description': str,
      'calorie_trend': float,        # slope (kcal/day)
      'trend_label': str,
      'next_week_prediction': int,   # predicted total kcal next 7 days
      'exercise_trends': [
          { 'exercise', 'slope', 'trend', 'sessions' }
      ],
      'weekly_comparison': {
          'this_week': int,
          'last_week': int,
          'delta_pct': float,
      }
    }
    """
    from app.models import Workout
    workouts = user.workouts.order_by(Workout.date).all()

    result = {
        'cluster': 0,
        'cluster_label': 'Beginner',
        'cluster_description': 'Just getting started — every session counts!',
        'calorie_trend': 0.0,
        'trend_label': 'Stable',
        'next_week_prediction': 0,
        'exercise_trends': [],
        'weekly_comparison': {'this_week': 0, 'last_week': 0, 'delta_pct': 0},
    }

    if not workouts:
        return result

    # ── Feature extraction ──
    now = datetime.utcnow().date()
    month_ago = now - timedelta(days=30)

    total_count = len(workouts)
    recent_count = sum(1 for w in workouts if w.date >= month_ago)
    total_cal = sum(w.calories for w in workouts)
    avg_cal = total_cal / total_count if total_count else 0
    unique_ex = len({w.exercise for w in workouts})

    # ── Cluster this user against 3 archetypes ──
    # Features: [workouts/month, avg_calories, unique_exercises]
    archetypes = [
        [2, 150, 2],    # Beginner
        [8, 300, 6],    # Intermediate
        [18, 500, 12],  # Advanced
    ]
    user_vec = [min(recent_count, 20), min(avg_cal, 600), min(unique_ex, 15)]
    cluster = min(range(3), key=lambda c: _distance(user_vec, archetypes[c]))
    labels_map = [
        ('Beginner',     '🌱', 'Just getting started — every session counts!'),
        ('Intermediate', '💪', 'Building solid habits — keep the momentum going!'),
        ('Advanced',     '🔥', 'High performer — focus on periodization and recovery.'),
    ]
    result['cluster'] = cluster
    result['cluster_label'], result['cluster_icon'], result['cluster_description'] = labels_map[cluster]

    # ── Calorie trend (linear regression over last 30 days by day) ──
    day0 = workouts[0].date
    day_cal = defaultdict(int)
    for w in workouts:
        day_cal[w.date] += w.calories

    if len(day_cal) >= 3:
        xs = [(d - day0).days for d in day_cal]
        ys = list(day_cal.values())
        slope, intercept = _linear_regression(xs, ys)
        result['calorie_trend'] = round(slope, 2)

        if slope > 5:
            result['trend_label'] = '📈 Increasing'
        elif slope < -5:
            result['trend_label'] = '📉 Decreasing'
        else:
            result['trend_label'] = '➡️ Stable'

        # Predict next 7 days
        last_day_x = max(xs)
        prediction = sum(
            max(0, int(slope * (last_day_x + i) + intercept))
            for i in range(1, 8)
        )
        result['next_week_prediction'] = prediction

    # ── Exercise-level trends ──
    ex_sessions = defaultdict(list)
    for w in workouts:
        if w.weight_kg and w.sets and w.reps:
            ex_sessions[w.exercise].append({
                'x': (w.date - day0).days,
                'y': w.sets * w.reps * w.weight_kg,
            })

    ex_trends = []
    for ex, sessions in ex_sessions.items():
        if len(sessions) >= 3:
            xs = [s['x'] for s in sessions]
            ys = [s['y'] for s in sessions]
            slope, _ = _linear_regression(xs, ys)
            ex_trends.append({
                'exercise': ex,
                'slope': round(slope, 2),
                'trend': '↑ Improving' if slope > 0.5 else ('↓ Declining' if slope < -0.5 else '→ Plateau'),
                'sessions': len(sessions),
            })

    result['exercise_trends'] = sorted(ex_trends, key=lambda x: abs(x['slope']), reverse=True)[:5]

    # ── Weekly comparison ──
    this_week_start = now - timedelta(days=now.weekday())
    last_week_start = this_week_start - timedelta(days=7)
    this_cal = sum(w.calories for w in workouts if w.date >= this_week_start)
    last_cal = sum(w.calories for w in workouts
                   if last_week_start <= w.date < this_week_start)
    delta = ((this_cal - last_cal) / last_cal * 100) if last_cal else 0
    result['weekly_comparison'] = {
        'this_week': this_cal,
        'last_week': last_cal,
        'delta_pct': round(delta, 1),
    }

    return result
