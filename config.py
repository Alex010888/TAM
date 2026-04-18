# -*- coding: utf-8 -*-
"""Configuración central de la aplicación."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "ingenio-mecanico-dev-cambiar-en-prod")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://root:@localhost/ingenio_mecanico?charset=utf8mb4",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads", "photos")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    # Fotos: tamaño máximo del lado mayor tras redimensionar (px) y calidad JPEG
    PHOTO_MAX_DIMENSION = 1600
    PHOTO_JPEG_QUALITY = 85
