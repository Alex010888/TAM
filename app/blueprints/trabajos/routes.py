# -*- coding: utf-8 -*-
"""CRUD de trabajos y cambio de estado (AJAX)."""
from datetime import datetime

from flask import jsonify, render_template, request
from sqlalchemy.orm import joinedload

from app.blueprints.trabajos import bp
from app.extensions import db
from app.models import Ayudante, Control, FotoTrabajo, Mecanico, Trabajo, Turno
from app.trabajo_utils import sincronizar_finalizado_en


def _parse_id_personal(val):
    if val is None or val == "":
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _personas_validas_para_turno(turno_id, mecanico_id, ayudante_id):
    """True si los IDs pertenecen al turno (o son None)."""
    if mecanico_id is not None:
        m = Mecanico.query.get(mecanico_id)
        if not m or m.turno_id != turno_id:
            return False
    if ayudante_id is not None:
        a = Ayudante.query.get(ayudante_id)
        if not a or a.turno_id != turno_id:
            return False
    return True


def _limpiar_personal_si_turno_incompatible(t):
    if t.mecanico_id:
        m = Mecanico.query.get(t.mecanico_id)
        if not m or m.turno_id != t.turno_id:
            t.mecanico_id = None
    if t.ayudante_id:
        a = Ayudante.query.get(t.ayudante_id)
        if not a or a.turno_id != t.turno_id:
            t.ayudante_id = None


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
        Trabajo.query.options(
            joinedload(Trabajo.turno),
            joinedload(Trabajo.mecanico),
            joinedload(Trabajo.ayudante),
        )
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


def _listas_personal_turno(turno_id):
    if not turno_id:
        return [], []
    mec = (
        Mecanico.query.filter_by(turno_id=turno_id, activo=True)
        .order_by(Mecanico.nombre)
        .all()
    )
    ayu = (
        Ayudante.query.filter_by(turno_id=turno_id, activo=True)
        .order_by(Ayudante.nombre)
        .all()
    )
    return mec, ayu


@bp.route("/nuevo")
def form_nuevo():
    turno = Turno.query.filter_by(activo=True).order_by(Turno.id.desc()).first()
    mecanicos, ayudantes = _listas_personal_turno(turno.id if turno else None)
    return render_template(
        "trabajos/form.html",
        trabajo=None,
        turno_activo=turno,
        mecanicos=mecanicos,
        ayudantes=ayudantes,
    )


@bp.route("/<int:trabajo_id>/editar")
def form_editar(trabajo_id):
    trabajo = (
        Trabajo.query.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .get_or_404(trabajo_id)
    )
    turno = Turno.query.get(trabajo.turno_id)
    mecanicos, ayudantes = _listas_personal_turno(trabajo.turno_id)
    return render_template(
        "trabajos/form.html",
        trabajo=trabajo,
        turno_activo=turno,
        mecanicos=mecanicos,
        ayudantes=ayudantes,
    )


@bp.route("/<int:trabajo_id>")
def detalle(trabajo_id):
    trabajo = (
        Trabajo.query.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .get_or_404(trabajo_id)
    )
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
    items = (
        q.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .order_by(Trabajo.id.desc())
        .limit(200)
        .all()
    )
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

    mid = _parse_id_personal(data.get("mecanico_id"))
    aid = _parse_id_personal(data.get("ayudante_id"))
    if not _personas_validas_para_turno(turno_id, mid, aid):
        return jsonify(
            {"ok": False, "error": "Mecánico o ayudante no válido para este turno"},
        ), 400

    t = Trabajo(
        turno_id=turno_id,
        equipo_nombre=equipo,
        descripcion=descripcion,
        estado=estado,
        mecanico_id=mid,
        ayudante_id=aid,
    )
    if estado == Trabajo.ESTADO_FINALIZADO:
        t.finalizado_en = datetime.utcnow()
    db.session.add(t)
    db.session.commit()
    t = (
        Trabajo.query.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .get(t.id)
    )
    return jsonify({"ok": True, "trabajo": t.to_dict(include_counts=True)})


@bp.route("/api/<int:trabajo_id>", methods=["GET"])
def api_obtener(trabajo_id):
    t = (
        Trabajo.query.options(
            joinedload(Trabajo.turno),
            joinedload(Trabajo.mecanico),
            joinedload(Trabajo.ayudante),
        ).get_or_404(trabajo_id)
    )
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
        _limpiar_personal_si_turno_incompatible(t)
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
    if "mecanico_id" in data or "ayudante_id" in data:
        mid = (
            _parse_id_personal(data.get("mecanico_id"))
            if "mecanico_id" in data
            else t.mecanico_id
        )
        aid = (
            _parse_id_personal(data.get("ayudante_id"))
            if "ayudante_id" in data
            else t.ayudante_id
        )
        if not _personas_validas_para_turno(t.turno_id, mid, aid):
            return jsonify(
                {"ok": False, "error": "Mecánico o ayudante no válido para este turno"},
            ), 400
        if "mecanico_id" in data:
            t.mecanico_id = mid
        if "ayudante_id" in data:
            t.ayudante_id = aid
    t.actualizado_en = datetime.utcnow()
    db.session.commit()
    t = (
        Trabajo.query.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .get(t.id)
    )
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
    t = (
        Trabajo.query.options(joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante))
        .get(t.id)
    )
    return jsonify({"ok": True, "trabajo": t.to_dict(include_counts=True)})
