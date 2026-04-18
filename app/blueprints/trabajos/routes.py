# -*- coding: utf-8 -*-
"""CRUD de trabajos y cambio de estado (AJAX)."""
from datetime import datetime

from flask import jsonify, render_template, request
from sqlalchemy.orm import joinedload

from app.blueprints.trabajos import bp
from app.extensions import db
from app.models import Control, FotoTrabajo, Trabajo, Turno
from app.trabajo_utils import sincronizar_finalizado_en


def _trabajo_valido_estado(estado):
    return estado in (
        Trabajo.ESTADO_PENDIENTE,
        Trabajo.ESTADO_EN_PROCESO,
        Trabajo.ESTADO_FINALIZADO,
    )


@bp.route("/tareas")
def gestion_tareas():
    """Listado y CRUD de todas las tareas (trabajos) registradas."""
    trabajos = (
        Trabajo.query.options(joinedload(Trabajo.turno))
        .order_by(Trabajo.actualizado_en.desc())
        .limit(400)
        .all()
    )
    turnos = Turno.query.order_by(Turno.fecha.desc(), Turno.id.desc()).limit(100).all()
    return render_template(
        "trabajos/gestion_tareas.html",
        trabajos=trabajos,
        turnos=turnos,
    )


@bp.route("/nuevo")
def form_nuevo():
    turno = Turno.query.filter_by(activo=True).order_by(Turno.id.desc()).first()
    return render_template("trabajos/form.html", trabajo=None, turno_activo=turno)


@bp.route("/<int:trabajo_id>/editar")
def form_editar(trabajo_id):
    trabajo = Trabajo.query.get_or_404(trabajo_id)
    turno = Turno.query.get(trabajo.turno_id)
    return render_template("trabajos/form.html", trabajo=trabajo, turno_activo=turno)


@bp.route("/<int:trabajo_id>")
def detalle(trabajo_id):
    trabajo = Trabajo.query.get_or_404(trabajo_id)
    controles = trabajo.controles.order_by(Control.creado_en.desc()).limit(50).all()
    fotos = trabajo.fotos.order_by(FotoTrabajo.creado_en.desc()).limit(30).all()
    return render_template(
        "trabajos/detalle.html",
        trabajo=trabajo,
        controles=controles,
        fotos=fotos,
    )


@bp.route("/api", methods=["GET"])
def api_lista():
    turno_id = request.args.get("turno_id", type=int)
    q = Trabajo.query
    if turno_id:
        q = q.filter_by(turno_id=turno_id)
    items = q.order_by(Trabajo.id.desc()).limit(200).all()
    return jsonify([t.to_dict(include_counts=True) for t in items])


@bp.route("/api", methods=["POST"])
def api_crear():
    data = request.get_json(silent=True) or {}
    turno_id = data.get("turno_id")
    equipo = (data.get("equipo_nombre") or "").strip()
    descripcion = (data.get("descripcion") or "").strip() or None
    estado = (data.get("estado") or Trabajo.ESTADO_PENDIENTE).strip()

    if not turno_id:
        return jsonify({"ok": False, "error": "turno_id requerido"}), 400
    if not Turno.query.get(turno_id):
        return jsonify({"ok": False, "error": "Turno no existe"}), 400
    if not equipo:
        return jsonify({"ok": False, "error": "Nombre de equipo requerido"}), 400
    if not _trabajo_valido_estado(estado):
        estado = Trabajo.ESTADO_PENDIENTE

    t = Trabajo(
        turno_id=turno_id,
        equipo_nombre=equipo,
        descripcion=descripcion,
        estado=estado,
    )
    if estado == Trabajo.ESTADO_FINALIZADO:
        t.finalizado_en = datetime.utcnow()
    db.session.add(t)
    db.session.commit()
    return jsonify({"ok": True, "trabajo": t.to_dict(include_counts=True)})


@bp.route("/api/<int:trabajo_id>", methods=["GET"])
def api_obtener(trabajo_id):
    t = Trabajo.query.options(joinedload(Trabajo.turno)).get_or_404(trabajo_id)
    d = t.to_dict(include_counts=True)
    if t.turno:
        d["turno_nombre"] = t.turno.nombre
        d["turno_fecha"] = t.turno.fecha.isoformat() if t.turno.fecha else None
    return jsonify({"ok": True, "trabajo": d})


@bp.route("/api/<int:trabajo_id>", methods=["PUT", "PATCH"])
def api_actualizar(trabajo_id):
    t = Trabajo.query.get_or_404(trabajo_id)
    data = request.get_json(silent=True) or {}
    if "turno_id" in data and data.get("turno_id") is not None:
        try:
            tid = int(data["turno_id"])
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "turno_id inválido"}), 400
        if not Turno.query.get(tid):
            return jsonify({"ok": False, "error": "Turno no existe"}), 400
        t.turno_id = tid
    if "equipo_nombre" in data:
        eq = (data.get("equipo_nombre") or "").strip()
        if eq:
            t.equipo_nombre = eq
    if "descripcion" in data:
        t.descripcion = (data.get("descripcion") or "").strip() or None
    if "estado" in data:
        est = data.get("estado")
        if _trabajo_valido_estado(est):
            ant = t.estado
            t.estado = est
            sincronizar_finalizado_en(t, ant, est)
    t.actualizado_en = datetime.utcnow()
    db.session.commit()
    return jsonify({"ok": True, "trabajo": t.to_dict(include_counts=True)})


@bp.route("/api/<int:trabajo_id>", methods=["DELETE"])
def api_eliminar(trabajo_id):
    t = Trabajo.query.get_or_404(trabajo_id)
    db.session.delete(t)
    db.session.commit()
    return jsonify({"ok": True})


@bp.route("/api/<int:trabajo_id>/estado", methods=["POST"])
def api_estado(trabajo_id):
    """Cambio rápido de estado desde el dashboard."""
    t = Trabajo.query.get_or_404(trabajo_id)
    data = request.get_json(silent=True) or {}
    est = (data.get("estado") or "").strip()
    if not _trabajo_valido_estado(est):
        return jsonify({"ok": False, "error": "Estado inválido"}), 400
    ant = t.estado
    t.estado = est
    sincronizar_finalizado_en(t, ant, est)
    t.actualizado_en = datetime.utcnow()
    db.session.commit()
    return jsonify({"ok": True, "trabajo": t.to_dict(include_counts=True)})
