# -*- coding: utf-8 -*-
"""API de controles / mediciones ligados a trabajos."""
from flask import jsonify, request

from app.blueprints.controles import bp
from app.extensions import db
from app.models import Control, Trabajo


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
    tipo = (data.get("tipo") or "").strip()
    valor = (data.get("valor") or "").strip() or None
    notas = (data.get("notas") or "").strip() or None

    if not trabajo_id:
        return jsonify({"ok": False, "error": "trabajo_id requerido"}), 400
    if not tipo:
        return jsonify({"ok": False, "error": "Tipo de control requerido"}), 400
    if not Trabajo.query.get(trabajo_id):
        return jsonify({"ok": False, "error": "Trabajo no existe"}), 400

    c = Control(trabajo_id=trabajo_id, tipo=tipo, valor=valor, notas=notas)
    db.session.add(c)
    db.session.commit()
    return jsonify({"ok": True, "control": c.to_dict()})


@bp.route("/api/<int:control_id>", methods=["DELETE"])
def api_eliminar(control_id):
    c = Control.query.get_or_404(control_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({"ok": True})
