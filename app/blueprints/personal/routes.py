# -*- coding: utf-8 -*-
"""CRUD de mecánicos y ayudantes por turno."""
from flask import jsonify, render_template, request

from app.blueprints.personal import bp
from app.extensions import db
from app.models import Ayudante, Mecanico, Turno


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
    return render_template(
        "personal/index.html",
        turnos=turnos,
        turno_actual=turno_actual,
        mecanicos=mecanicos,
        ayudantes=ayudantes,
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
