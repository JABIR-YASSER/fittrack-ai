from flask import Blueprint

achievements = Blueprint('achievements', __name__)

from app.achievements import routes  # noqa
