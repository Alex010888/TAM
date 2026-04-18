# -*- coding: utf-8 -*-
from flask import redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from app.blueprints.auth import bp
from app.models import Usuario


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = Usuario.query.filter(
            Usuario.username == username, Usuario.activo.is_(True)
        ).first()
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            session["username"] = user.username
            session["nombre"] = user.nombre
            session["rol"] = user.rol
            nxt = request.form.get("next") or request.args.get("next") or url_for("dashboard")
            if isinstance(nxt, str) and nxt.startswith("/"):
                return redirect(nxt)
            return redirect(url_for("dashboard"))
        error = "Usuario o contraseña incorrectos."
    return render_template("auth/login.html", error=error)


@bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
