# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("trabajos", __name__)

from app.blueprints.trabajos import routes  # noqa: E402, F401
