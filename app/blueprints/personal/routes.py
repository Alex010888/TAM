# -*- coding: utf-8 -*-
"""CRUD de mecánicos y ayudantes por turno."""
from flask import jsonify, render_template, request
from sqlalchemy.orm import joinedload

from app.blueprints.personal import bp
from app.extensions import db
from app.models import Ayudante, Mecanico, Turno, TurnoSupervisor, Usuario


def _turno_o_404(turno_id):
    return Turno.query.get_or_404(turno_id)


@bp.route("/")
def index():
    turnos = Turno.query.order_by(Turno.fecha.desc(), Turno.id.desc()).limit(60).all()
    turno_id = request.args.get("turno_id", type=int)
    if not turno_id and turnos:
        activo = next((t for t in turnos if t.activo), None)
        turno_id = activo.id if activo else turnos[0].id
    turno_actual = Turno.query.get(turno_id) if turno_id else None
    mecanicos = []
    ayudantes = []
    supervisores_turno = []
    if turno_actual:
        mecanicos = (
            Mecanico.query.filter_by(turno_id=turno_actual.id)
            .order_by(Mecanico.activo.desc(), Mecanico.nombre)
            .all()
        )
        ayudantes = (
            Ayudante.query.filter_by(turno_id=turno_actual.id)
            .order_by(Ayudante.activo.desc(), Ayudante.nombre)
            .all()
        )
        supervisores_turno = (
            TurnoSupervisor.query.filter_by(turno_id=turno_actual.id)
            .options(joinedload(TurnoSupervisor.usuario))
            .order_by(TurnoSupervisor.creado_en.asc())
            .all()
        )
    return render_template(
        "personal/index.html",
        turnos=turnos,
        turno_actual=turno_actual,
        mecanicos=mecanicos,
        ayudantes=ayudantes,
        supervisores_turno=supervisores_turno,
    )


# --- Mecánicos ---


@bp.route("/api/mecanicos", methods=["GET"])
def api_mecanicos_lista():
    tid = request.args.get("turno_id", type=int)
    if not tid:
        return jsonify({"ok": True, "items": []})
    solo_activos = request.args.get("solo_activos", "0") == "1"
    q = Mecanico.query.filter_by(turno_id=tid)
    if solo_activos:
        q = q.filter_by(activo=True)
    items = q.order_by(Mecanico.nombre).all()
    return jsonify({"ok": True, "items": [m.to_dict() for m in items]})


@bp.route("/api/mecanicos", methods=["POST"])
def api_mecanicos_crear():
    data = request.get_json(silent=True) or {}
    tid = data.get("turno_id")
    nombre = (data.get("nombre") or "").strip()
    if not tid:
        return jsonify({"ok": False, "error": "turno_id requerido"}), 400
    _turno_o_404(int(tid))
    if not nombre:
        return jsonify({"ok": False, "error": "Nombre requerido"}), 400
    notas = (data.get("notas") or "").strip() or None
    m = Mecanico(turno_id=int(tid), nombre=nombre, notas=notas, activo=True)
    db.session.add(m)
    db.session.commit()
    return jsonify({"ok": True, "item": m.to_dict()})


@bp.route("/api/mecanicos/<int:mid>", methods=["PATCH"])
def api_mecanicos_actualizar(mid):
    m = Mecanico.query.get_or_404(mid)
    data = request.get_json(silent=True) or {}
    if "nombre" in data:
        n = (data.get("nombre") or "").strip()
        if n:
            m.nombre = n
    if "notas" in data:
        m.notas = (data.get("notas") or "").strip() or None
    if "activo" in data:
        m.activo = bool(data.get("activo"))
    db.session.commit()
    return jsonify({"ok": True, "item": m.to_dict()})


@bp.route("/api/mecanicos/<int:mid>", methods=["DELETE"])
def api_mecanicos_eliminar(mid):
    m = Mecanico.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    return jsonify({"ok": True})


# --- Ayudantes ---


@bp.route("/api/ayudantes", methods=["GET"])
def api_ayudantes_lista():
    tid = request.args.get("turno_id", type=int)
    if not tid:
        return jsonify({"ok": True, "items": []})
    solo_activos = request.args.get("solo_activos", "0") == "1"
    q = Ayudante.query.filter_by(turno_id=tid)
    if solo_activos:
        q = q.filter_by(activo=True)
    items = q.order_by(Ayudante.nombre).all()
    return jsonify({"ok": True, "items": [a.to_dict() for a in items]})


@bp.route("/api/ayudantes", methods=["POST"])
def api_ayudantes_crear():
    data = request.get_json(silent=True) or {}
    tid = data.get("turno_id")
    nombre = (data.get("nombre") or "").strip()
    if not tid:
        return jsonify({"ok": False, "error": "turno_id requerido"}), 400
    _turno_o_404(int(tid))
    if not nombre:
        return jsonify({"ok": False, "error": "Nombre requerido"}), 400
    notas = (data.get("notas") or "").strip() or None
    a = Ayudante(turno_id=int(tid), nombre=nombre, notas=notas, activo=True)
    db.session.add(a)
    db.session.commit()
    return jsonify({"ok": True, "item": a.to_dict()})


@bp.route("/api/ayudantes/<int:aid>", methods=["PATCH"])
def api_ayudantes_actualizar(aid):
    a = Ayudante.query.get_or_404(aid)
    data = request.get_json(silent=True) or {}
    if "nombre" in data:
        n = (data.get("nombre") or "").strip()
        if n:
            a.nombre = n
    if "notas" in data:
        a.notas = (data.get("notas") or "").strip() or None
    if "activo" in data:
        a.activo = bool(data.get("activo"))
    db.session.commit()
    return jsonify({"ok": True, "item": a.to_dict()})


@bp.route("/api/ayudantes/<int:aid>", methods=["DELETE"])
def api_ayudantes_eliminar(aid):
    a = Ayudante.query.get_or_404(aid)
    db.session.delete(a)
    db.session.commit()
    return jsonify({"ok": True})


# --- Supervisores de turno (usuarios admin / supervisor del sistema) ---


def _usuario_puede_supervisar_turno(u):
    return u and u.activo and u.rol in (
        Usuario.ROL_ADMINISTRADOR,
        Usuario.ROL_SUPERVISOR,
    )


@bp.route("/api/usuarios-supervision", methods=["GET"])
def api_usuarios_supervision():
    """Lista usuarios del sistema que pueden asignarse como supervisores de turno."""
    q = (
        Usuario.query.filter(Usuario.activo.is_(True))
        .filter(
            Usuario.rol.in_(
                (Usuario.ROL_ADMINISTRADOR, Usuario.ROL_SUPERVISOR),
            )
        )
        .order_by(Usuario.nombre)
        .all()
    )
    return jsonify(
        {
            "ok": True,
            "items": [
                {
                    "id": u.id,
                    "nombre": u.nombre,
                    "username": u.username,
                    "rol": u.rol,
                }
                for u in q
            ],
        }
    )


@bp.route("/api/supervisores-turno", methods=["GET"])
def api_supervisores_turno_lista():
    tid = request.args.get("turno_id", type=int)
    if not tid:
        return jsonify({"ok": True, "items": []})
    items = (
        TurnoSupervisor.query.filter_by(turno_id=tid)
        .order_by(TurnoSupervisor.creado_en.asc())
        .all()
    )
    return jsonify({"ok": True, "items": [s.to_dict() for s in items]})


@bp.route("/api/supervisores-turno", methods=["POST"])
def api_supervisores_turno_crear():
    data = request.get_json(silent=True) or {}
    tid = data.get("turno_id")
    uid = data.get("usuario_id")
    if not tid or not uid:
        return jsonify({"ok": False, "error": "turno_id y usuario_id requeridos"}), 400
    _turno_o_404(int(tid))
    u = Usuario.query.get(int(uid))
    if not _usuario_puede_supervisar_turno(u):
        return jsonify({"ok": False, "error": "Usuario no válido para supervisión"}), 400
    if TurnoSupervisor.query.filter_by(
        turno_id=int(tid), usuario_id=int(uid)
    ).first():
        return jsonify({"ok": False, "error": "Ese usuario ya está asignado"}), 400
    s = TurnoSupervisor(turno_id=int(tid), usuario_id=int(uid))
    db.session.add(s)
    db.session.commit()
    return jsonify({"ok": True, "item": s.to_dict()})


@bp.route("/api/supervisores-turno/<int:sid>", methods=["DELETE"])
def api_supervisores_turno_eliminar(sid):
    s = TurnoSupervisor.query.get_or_404(sid)
    db.session.delete(s)
    db.session.commit()
    return jsonify({"ok": True})
