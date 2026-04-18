# -*- coding: utf-8 -*-
from flask import Blueprint

bp = Blueprint("fotos", __name__)

from app.blueprints.fotos import routes  # noqa: E402, F401
