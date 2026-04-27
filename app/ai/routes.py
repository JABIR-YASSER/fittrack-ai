from flask import render_template
from flask_login import login_required, current_user
from app.ai import ai
from app.ai.recommender import generate_recommendations
from app.ai.ml_engine import analyse_user


@ai.route('/')
@login_required
def recommendations():
    recs = generate_recommendations(current_user)
    ml   = analyse_user(current_user)
    return render_template('ai/recommendations.html', recs=recs, ml=ml)
