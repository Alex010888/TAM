# -*- coding: utf-8 -*-
"""Subida y listado de fotos por trabajo."""
import os
import uuid

from werkzeug.utils import secure_filename

from flask import current_app, jsonify, request

from app.blueprints.fotos import bp
from app.extensions import db
from app.imagen_utils import redimensionar_foto_bytes
from app.models import FotoTrabajo, Trabajo


def _allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in current_app.config["ALLOWED_EXTENSIONS"]
    )


@bp.route("/trabajo/<int:trabajo_id>", methods=["GET"])
def listar_por_trabajo(trabajo_id):
    Trabajo.query.get_or_404(trabajo_id)
    items = (
        FotoTrabajo.query.filter_by(trabajo_id=trabajo_id)
        .order_by(FotoTrabajo.creado_en.desc())
        .limit(50)
        .all()
    )
    return jsonify({"ok": True, "fotos": [f.to_dict() for f in items]})


@bp.route("/upload", methods=["POST"])
def upload():
    """Multipart: trabajo_id + file. Guarda en static/uploads/photos."""
    trabajo_id = request.form.get("trabajo_id", type=int)
    if not trabajo_id:
        return jsonify({"ok": False, "error": "trabajo_id requerido"}), 400
    if not Trabajo.query.get(trabajo_id):
        return jsonify({"ok": False, "error": "Trabajo no existe"}), 400

    if "file" not in request.files:
        return jsonify({"ok": False, "error": "Archivo no enviado"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"ok": False, "error": "Nombre de archivo vacío"}), 400
    if not _allowed_file(file.filename):
        return jsonify({"ok": False, "error": "Tipo de archivo no permitido"}), 400

    safe_name = secure_filename(file.filename)
    max_dim = int(current_app.config.get("PHOTO_MAX_DIMENSION", 1600))
    jpeg_q = int(current_app.config.get("PHOTO_JPEG_QUALITY", 85))
    raw = file.read()
    if not raw:
        return jsonify({"ok": False, "error": "Archivo vacío"}), 400
    try:
        jpeg_bytes = redimensionar_foto_bytes(raw, max_dim, jpeg_q)
    except Exception:
        return jsonify({"ok": False, "error": "No se pudo procesar la imagen"}), 400

    unique = f"{uuid.uuid4().hex}.jpg"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    path_fs = os.path.join(upload_dir, unique)
    with open(path_fs, "wb") as out:
        out.write(jpeg_bytes)

    # Ruta servida por Flask static (siempre JPEG tras procesar)
    rel = f"uploads/photos/{unique}"
    foto = FotoTrabajo(
        trabajo_id=trabajo_id,
        nombre_archivo=safe_name or unique,
        ruta_relativa=rel,
    )
    db.session.add(foto)
    db.session.commit()
    return jsonify({"ok": True, "foto": foto.to_dict()})


@bp.route("/api/<int:foto_id>", methods=["DELETE"])
def api_eliminar(foto_id):
    foto = FotoTrabajo.query.get_or_404(foto_id)
    fs_path = os.path.join(current_app.static_folder, foto.ruta_relativa)
    if os.path.isfile(fs_path):
        try:
            os.remove(fs_path)
        except OSError:
            pass
    db.session.delete(foto)
    db.session.commit()
    return jsonify({"ok": True})
