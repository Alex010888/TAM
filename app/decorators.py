# -*- coding: utf-8 -*-
"""Decoradores de autenticación y roles."""
from functools import wraps

from flask import abort, redirect, request, session, url_for


def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login", next=request.url))
        return f(*args, **kwargs)

    return wrapped


def supervisor_required(f):
    """Gestión de cuentas: supervisores y administradores (mismos permisos)."""

    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login", next=request.url))
        if session.get("rol") not in ("supervisor", "administrador"):
            abort(403)
        return f(*args, **kwargs)

    return wrapped
