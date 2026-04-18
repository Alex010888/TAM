# -*- coding: utf-8 -*-
"""Rutas API y vistas HTML del módulo Turnos."""
from datetime import date
from typing import Optional

from flask import jsonify, render_template, request

from app.blueprints.turnos import bp
from app.extensions import db
from app.models import Turno, Trabajo


def _franja_desde_payload(data) -> Optional[str]:
    v = (data.get("franja") or "").strip().lower()
    if v in Turno.FRANJAS_VALIDAS:
        return v
    return None


@bp.route("/")
def lista_turnos():
    """Listado de turnos (pantalla secundaria)."""
    turnos = Turno.query.order_by(Turno.fecha.desc(), Turno.id.desc()).limit(50).all()
    return render_template("turnos/lista.html", turnos=turnos)


@bp.route("/api", methods=["GET"])
def api_lista():
    items = Turno.query.order_by(Turno.id.desc()).limit(100).all()
    return jsonify([t.to_dict() for t in items])


@bp.route("/api", methods=["POST"])
def api_crear():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    if not nombre:
        return jsonify({"ok": False, "error": "Nombre requerido"}), 400
    fecha_str = data.get("fecha")
    try:
        f = date.fromisoformat(fecha_str) if fecha_str else date.today()
    except ValueError:
        return jsonify({"ok": False, "error": "Fecha inválida"}), 400
    notas = (data.get("notas") or "").strip() or None
    sup = (data.get("supervisor_turno") or "").strip() or None
    activar = bool(data.get("activar"))
    franja = _franja_desde_payload(data)

    t = Turno(
        nombre=nombre,
        fecha=f,
        notas=notas,
        supervisor_turno=sup,
        franja=franja,
        activo=False,
    )
    db.session.add(t)
    if activar:
        Turno.query.update({"activo": False})
        t.activo = True
    db.session.commit()
    return jsonify({"ok": True, "turno": t.to_dict()})


@bp.route("/api/<int:turno_id>/activar", methods=["POST"])
def api_activar(turno_id):
    t = Turno.query.get_or_404(turno_id)
    Turno.query.update({"activo": False})
    t.activo = True
    db.session.commit()
    return jsonify({"ok": True, "turno": t.to_dict()})


@bp.route("/api/activo", methods=["GET"])
def api_activo():
    t = Turno.query.filter_by(activo=True).order_by(Turno.id.desc()).first()
    if not t:
        return jsonify({"ok": True, "turno": None})
    n_trabajos = Trabajo.query.filter_by(turno_id=t.id).count()
    d = t.to_dict()
    d["num_trabajos"] = n_trabajos
    return jsonify({"ok": True, "turno": d})


@bp.route("/api/<int:turno_id>", methods=["PATCH", "DELETE"])
def api_turno_patch_o_eliminar(turno_id):
    t = Turno.query.get_or_404(turno_id)
    if request.method == "DELETE":
        if t.activo:
            return jsonify({"ok": False, "error": "No se puede eliminar el turno activo"}), 400
        db.session.delete(t)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(silent=True) or {}
    if "nombre" in data:
        n = (data.get("nombre") or "").strip()
        if n:
            t.nombre = n
    if "notas" in data:
        t.notas = (data.get("notas") or "").strip() or None
    if "supervisor_turno" in data:
        t.supervisor_turno = (data.get("supervisor_turno") or "").strip() or None
    if "franja" in data:
        t.franja = _franja_desde_payload(data)
    db.session.commit()
    return jsonify({"ok": True, "turno": t.to_dict()})
