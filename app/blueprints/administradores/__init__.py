# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("administradores", __name__)

from app.blueprints.administradores import routes  # noqa: E402, F401
