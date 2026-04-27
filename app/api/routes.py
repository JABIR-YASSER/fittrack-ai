"""
REST API — FitTrack AI
======================
JWT-protected JSON endpoints for workout CRUD.

Auth flow:
  POST /api/auth/token   → get JWT access token
  Use header:  Authorization: Bearer <token>
"""
from flask import request, jsonify
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt_identity
)
from app.api import api
from app import db
from app.models import User, Workout
from datetime import date as date_type


# ── Auth ────────────────────────────────────────────────────────────────────

@api.route('/auth/token', methods=['POST'])
def get_token():
    """POST /api/auth/token — returns JWT access token"""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    email = data.get('email', '').strip()
    password = data.get('password', '')
    if not email or not password:
        return jsonify({'error': 'email and password required'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'user': {'id': user.id, 'username': user.username, 'email': user.email}
    }), 200


# ── Workouts CRUD ────────────────────────────────────────────────────────────

@api.route('/workouts', methods=['GET'])
@jwt_required()
def list_workouts():
    """GET /api/workouts — list all workouts for authenticated user"""
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)

    page     = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    category = request.args.get('category', '')

    q = user.workouts.order_by(Workout.date.desc())
    if category:
        q = q.filter(Workout.category == category)

    paginated = q.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'workouts': [w.to_dict() for w in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'page': page,
    }), 200


@api.route('/workouts', methods=['POST'])
@jwt_required()
def create_workout():
    """POST /api/workouts — create a new workout"""
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    errors = _validate_workout(data)
    if errors:
        return jsonify({'errors': errors}), 422

    w = Workout(
        user_id=user_id,
        exercise=data['exercise'].strip(),
        category=data.get('category', 'strength'),
        muscle_group=data.get('muscle_group') or None,
        sets=data.get('sets'),
        reps=data.get('reps'),
        weight_kg=data.get('weight_kg'),
        duration_min=data.get('duration_min'),
        calories=int(data['calories']),
        date=_parse_date(data.get('date')),
        notes=data.get('notes') or None,
    )
    db.session.add(w)
    db.session.commit()

    # Check achievements silently
    _check_achievements(User.query.get(user_id))

    return jsonify({'workout': w.to_dict(), 'message': 'Workout created'}), 201


@api.route('/workouts/<int:workout_id>', methods=['PUT'])
@jwt_required()
def update_workout(workout_id):
    """PUT /api/workouts/<id> — update a workout"""
    user_id = int(get_jwt_identity())
    w = Workout.query.get_or_404(workout_id)

    if w.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    data = request.get_json(silent=True) or {}

    if 'exercise'    in data: w.exercise    = data['exercise'].strip()
    if 'category'    in data: w.category    = data['category']
    if 'muscle_group'in data: w.muscle_group = data['muscle_group'] or None
    if 'sets'        in data: w.sets        = data['sets']
    if 'reps'        in data: w.reps        = data['reps']
    if 'weight_kg'   in data: w.weight_kg   = data['weight_kg']
    if 'duration_min'in data: w.duration_min= data['duration_min']
    if 'calories'    in data: w.calories    = int(data['calories'])
    if 'date'        in data: w.date        = _parse_date(data['date'])
    if 'notes'       in data: w.notes       = data['notes'] or None

    db.session.commit()
    return jsonify({'workout': w.to_dict(), 'message': 'Workout updated'}), 200


@api.route('/workouts/<int:workout_id>', methods=['DELETE'])
@jwt_required()
def delete_workout(workout_id):
    """DELETE /api/workouts/<id> — delete a workout"""
    user_id = int(get_jwt_identity())
    w = Workout.query.get_or_404(workout_id)

    if w.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403

    db.session.delete(w)
    db.session.commit()
    return jsonify({'message': 'Workout deleted'}), 200


@api.route('/workouts/<int:workout_id>', methods=['GET'])
@jwt_required()
def get_workout(workout_id):
    """GET /api/workouts/<id> — get a single workout"""
    user_id = int(get_jwt_identity())
    w = Workout.query.get_or_404(workout_id)
    if w.user_id != user_id:
        return jsonify({'error': 'Forbidden'}), 403
    return jsonify({'workout': w.to_dict()}), 200


# ── Stats endpoint ───────────────────────────────────────────────────────────

@api.route('/stats', methods=['GET'])
@jwt_required()
def stats():
    """GET /api/stats — summary statistics"""
    from sqlalchemy import func
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    total_cal = user.workouts.with_entities(func.sum(Workout.calories)).scalar() or 0
    return jsonify({
        'total_workouts': user.workouts.count(),
        'total_calories': int(total_cal),
        'username': user.username,
        'goal': user.goal,
    }), 200


# ── Helpers ──────────────────────────────────────────────────────────────────

VALID_CATEGORIES = {'strength', 'cardio', 'flexibility', 'hiit'}


def _validate_workout(data):
    errors = {}
    if not data.get('exercise', '').strip():
        errors['exercise'] = 'Exercise name is required'
    if data.get('category') and data['category'] not in VALID_CATEGORIES:
        errors['category'] = f'Must be one of {VALID_CATEGORIES}'
    if 'calories' not in data:
        errors['calories'] = 'Calories is required'
    else:
        try:
            c = int(data['calories'])
            if c < 0:
                errors['calories'] = 'Must be >= 0'
        except (ValueError, TypeError):
            errors['calories'] = 'Must be an integer'
    return errors


def _parse_date(d):
    if not d:
        return date_type.today()
    if isinstance(d, date_type):
        return d
    try:
        return date_type.fromisoformat(str(d))
    except ValueError:
        return date_type.today()


def _check_achievements(user):
    """Silently unlock any newly earned achievements."""
    try:
        from app.achievements.engine import check_and_unlock
        check_and_unlock(user)
    except Exception:
        pass
