# -*- coding: utf-8 -*-
"""API de insumos usados en reparaciones (modelo Control)."""
from flask import jsonify, request

from app.blueprints.controles import bp
from app.extensions import db
from app.models import Control, Trabajo


def _extraer_insumo_cantidad_obs(data):
    insumo = (data.get("insumo") or data.get("tipo") or "").strip()
    cant = (data.get("cantidad") or data.get("valor") or "").strip() or None
    obs = (data.get("observaciones") or data.get("notas") or "").strip() or None
    return insumo, cant, obs


@bp.route("/trabajo/<int:trabajo_id>", methods=["GET"])
def listar_por_trabajo(trabajo_id):
    Trabajo.query.get_or_404(trabajo_id)
    items = (
        Control.query.filter_by(trabajo_id=trabajo_id)
        .order_by(Control.creado_en.desc())
        .limit(100)
        .all()
    )
    return jsonify({"ok": True, "controles": [c.to_dict() for c in items]})


@bp.route("/api", methods=["POST"])
def api_crear():
    data = request.get_json(silent=True) or {}
    trabajo_id = data.get("trabajo_id")
    insumo, cantidad, observaciones = _extraer_insumo_cantidad_obs(data)

    if not trabajo_id:
        return jsonify({"ok": False, "error": "trabajo_id requerido"}), 400
    if not insumo:
        return jsonify({"ok": False, "error": "Insumo / material requerido"}), 400
    if not cantidad:
        return jsonify({"ok": False, "error": "Cantidad requerida"}), 400
    if not Trabajo.query.get(trabajo_id):
        return jsonify({"ok": False, "error": "Trabajo no existe"}), 400

    c = Control(
        trabajo_id=trabajo_id,
        insumo=insumo,
        cantidad=cantidad,
        observaciones=observaciones,
    )
    db.session.add(c)
    db.session.commit()
    return jsonify({"ok": True, "control": c.to_dict()})


@bp.route("/api/<int:control_id>", methods=["DELETE"])
def api_eliminar(control_id):
    c = Control.query.get_or_404(control_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({"ok": True})
