from flask import Blueprint

workouts = Blueprint('workouts', __name__)

from app.workouts import routes  # noqa
