# -*- coding: utf-8 -*-
"""CRUD de administradores (solo supervisores)."""
from flask import jsonify, render_template, request, session
from werkzeug.security import generate_password_hash

from app.blueprints.administradores import bp
from app.decorators import supervisor_required
from app.extensions import db
from app.models import Usuario


@bp.route("/")
@supervisor_required
def index():
    usuarios = Usuario.query.order_by(Usuario.rol.desc(), Usuario.username.asc()).all()
    return render_template("administradores/index.html", usuarios=usuarios)


@bp.route("/api", methods=["POST"])
@supervisor_required
def api_crear():
    """Alta de administrador (no se crean supervisores desde aquí)."""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    nombre = (data.get("nombre") or username).strip() or username
    if not username or len(username) < 2:
        return jsonify({"ok": False, "error": "Usuario inválido"}), 400
    if len(password) < 6:
        return jsonify({"ok": False, "error": "Contraseña mínimo 6 caracteres"}), 400
    if Usuario.query.filter_by(username=username).first():
        return jsonify({"ok": False, "error": "Ese usuario ya existe"}), 400
    u = Usuario(
        username=username,
        password_hash=generate_password_hash(password),
        nombre=nombre,
        rol=Usuario.ROL_ADMINISTRADOR,
        activo=True,
    )
    db.session.add(u)
    db.session.commit()
    return jsonify({"ok": True, "usuario": u.to_dict()})


@bp.route("/api/<int:user_id>", methods=["PATCH"])
@supervisor_required
def api_actualizar(user_id):
    u = Usuario.query.get_or_404(user_id)
    if u.rol == Usuario.ROL_SUPERVISOR and u.id != session.get("user_id"):
        return jsonify({"ok": False, "error": "No se puede editar a otro supervisor"}), 403
    data = request.get_json(silent=True) or {}
    if "nombre" in data:
        n = (data.get("nombre") or "").strip()
        if n:
            u.nombre = n
    if "activo" in data:
        if u.id == session.get("user_id") and not data.get("activo"):
            return jsonify({"ok": False, "error": "No puede desactivar su propia cuenta"}), 400
        if u.id != session.get("user_id"):
            u.activo = bool(data.get("activo"))
    if data.get("password"):
        pwd = data.get("password") or ""
        if len(pwd) < 6:
            return jsonify({"ok": False, "error": "Contraseña mínimo 6 caracteres"}), 400
        u.password_hash = generate_password_hash(pwd)
    db.session.commit()
    return jsonify({"ok": True, "usuario": u.to_dict()})


@bp.route("/api/<int:user_id>", methods=["DELETE"])
@supervisor_required
def api_eliminar(user_id):
    u = Usuario.query.get_or_404(user_id)
    if u.id == session.get("user_id"):
        return jsonify({"ok": False, "error": "No puede eliminar su propia cuenta"}), 400
    if u.rol == Usuario.ROL_SUPERVISOR:
        return jsonify({"ok": False, "error": "No se eliminan cuentas supervisor"}), 400
    db.session.delete(u)
    db.session.commit()
    return jsonify({"ok": True})
