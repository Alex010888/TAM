# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("personal", __name__)

from app.blueprints.personal import routes  # noqa: E402, F401
