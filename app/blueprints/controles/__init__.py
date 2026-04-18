# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("controles", __name__)

from app.blueprints.controles import routes  # noqa: E402, F401
