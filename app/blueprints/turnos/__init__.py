# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("turnos", __name__)

from app.blueprints.turnos import routes  # noqa: E402, F401
