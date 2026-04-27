from flask import render_template, jsonify
from flask_login import login_required, current_user
from app.achievements import achievements
from app.achievements.engine import get_all_with_status, check_and_unlock


@achievements.route('/')
@login_required
def index():
    newly = check_and_unlock(current_user)
    all_achievements = get_all_with_status(current_user)
    unlocked_count = sum(1 for a in all_achievements if a['unlocked'])
    return render_template('achievements/index.html',
                           achievements=all_achievements,
                           unlocked_count=unlocked_count,
                           total=len(all_achievements),
                           newly_unlocked=newly)


@achievements.route('/check')
@login_required
def check():
    """AJAX endpoint: check for new achievements"""
    newly = check_and_unlock(current_user)
    return jsonify({
        'newly_unlocked': [{'name': a.name, 'icon': a.icon} for a in newly]
    })
