"""
Achievements Engine
===================
Evaluates ACHIEVEMENT_DEFINITIONS against a user
and unlocks any newly completed achievements.
"""
from app.models import Achievement, UserAchievement, ACHIEVEMENT_DEFINITIONS
from app import db


def seed_achievements():
    """Ensure all achievement definitions exist in the DB (called on app start)."""
    for defn in ACHIEVEMENT_DEFINITIONS:
        if not Achievement.query.filter_by(slug=defn['slug']).first():
            a = Achievement(
                slug=defn['slug'],
                name=defn['name'],
                description=defn['description'],
                icon=defn['icon'],
                color=defn['color'],
            )
            db.session.add(a)
    db.session.commit()


def check_and_unlock(user):
    """
    Evaluate all achievement conditions for the user.
    Unlock any that are newly completed.
    Returns list of newly unlocked Achievement objects.
    """
    newly_unlocked = []
    already_unlocked_slugs = {
        ua.achievement.slug for ua in user.user_achievements.all()
    }

    for defn in ACHIEVEMENT_DEFINITIONS:
        if defn['slug'] in already_unlocked_slugs:
            continue
        try:
            if defn['condition'](user):
                achievement = Achievement.query.filter_by(slug=defn['slug']).first()
                if achievement:
                    ua = UserAchievement(
                        user_id=user.id,
                        achievement_id=achievement.id
                    )
                    db.session.add(ua)
                    newly_unlocked.append(achievement)
        except Exception:
            pass  # never crash the app for achievement logic

    if newly_unlocked:
        db.session.commit()

    return newly_unlocked


def get_all_with_status(user):
    """
    Returns all achievement definitions with unlock status and date.
    """
    ua_map = {
        ua.achievement.slug: ua.unlocked_at
        for ua in user.user_achievements.all()
    }
    result = []
    for defn in ACHIEVEMENT_DEFINITIONS:
        result.append({
            'slug': defn['slug'],
            'name': defn['name'],
            'description': defn['description'],
            'icon': defn['icon'],
            'color': defn['color'],
            'unlocked': defn['slug'] in ua_map,
            'unlocked_at': ua_map.get(defn['slug']),
        })
    return result
