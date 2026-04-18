# -*- coding: utf-8 -*-
"""CRUD de administradores (supervisores y administradores del sistema)."""
from flask import jsonify, render_template, request, session
from werkzeug.security import generate_password_hash
from sqlalchemy.orm import joinedload, selectinload

from app.blueprints.administradores import bp
from app.decorators import supervisor_required
from app.extensions import db
from app.models import Turno, TurnoSupervisor, Usuario


def _normalizar_turno_ids(raw):
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    seen = set()
    for x in raw:
        try:
            tid = int(x)
        except (TypeError, ValueError):
            continue
        if tid > 0 and tid not in seen:
            seen.add(tid)
            out.append(tid)
    return out


def _sincronizar_supervision_turnos(usuario_id, turno_ids):
    """Reemplaza asignaciones TurnoSupervisor para este usuario."""
    TurnoSupervisor.query.filter_by(usuario_id=usuario_id).delete(
        synchronize_session=False
    )
    for tid in turno_ids:
        if Turno.query.get(tid):
            db.session.add(
                TurnoSupervisor(turno_id=tid, usuario_id=usuario_id)
            )


@bp.route("/")
@supervisor_required
def index():
    usuarios = (
        Usuario.query.options(
            selectinload(Usuario.supervisiones_turno).joinedload(TurnoSupervisor.turno)
        )
        .order_by(Usuario.rol.desc(), Usuario.username.asc())
        .all()
    )
    turnos = Turno.query.order_by(Turno.fecha.desc(), Turno.id.desc()).limit(60).all()
    turno_id = request.args.get("turno_id", type=int)
    if not turno_id and turnos:
        activo = next((t for t in turnos if t.activo), None)
        turno_id = activo.id if activo else turnos[0].id
    turno_actual = Turno.query.get(turno_id) if turno_id else None
    if turnos and turno_actual is None:
        activo = next((t for t in turnos if t.activo), None)
        turno_actual = activo or turnos[0]
    return render_template(
        "administradores/index.html",
        usuarios=usuarios,
        turnos=turnos,
        turno_actual=turno_actual,
    )


@bp.route("/api", methods=["POST"])
@supervisor_required
def api_crear():
    """Alta de administrador (rol administrador; mismas funciones de supervisor en la app)."""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    nombre = (data.get("nombre") or username).strip() or username
    raw_tid = data.get("turno_id")
    if raw_tid is not None and str(raw_tid).strip() != "":
        try:
            tid_one = int(raw_tid)
            turno_ids = [tid_one] if Turno.query.get(tid_one) else []
        except (TypeError, ValueError):
            turno_ids = []
    else:
        turno_ids = _normalizar_turno_ids(data.get("turno_ids"))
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
    db.session.flush()
    _sincronizar_supervision_turnos(u.id, turno_ids)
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
    if "turno_ids" in data:
        _sincronizar_supervision_turnos(
            u.id, _normalizar_turno_ids(data.get("turno_ids"))
        )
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
