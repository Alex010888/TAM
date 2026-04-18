# -*- coding: utf-8 -*-
"""Lógica de estado de trabajos y marca de finalización."""
from datetime import datetime

from app.models import Trabajo


def sincronizar_finalizado_en(trabajo: Trabajo, estado_anterior: str, estado_nuevo: str) -> None:
    """
    Al pasar a finalizado: guarda instante de cierre.
    Al salir de finalizado: limpia (se volverá a registrar al cerrar otra vez).
    """
    if estado_nuevo == Trabajo.ESTADO_FINALIZADO and estado_anterior != Trabajo.ESTADO_FINALIZADO:
        trabajo.finalizado_en = datetime.utcnow()
    elif estado_nuevo != Trabajo.ESTADO_FINALIZADO:
        trabajo.finalizado_en = None


def humanizar_duracion(delta) -> str:
    """Texto legible en español para un timedelta."""
    if delta is None:
        return "—"
    total = int(delta.total_seconds())
    if total < 0:
        total = 0
    dias, resto = divmod(total, 86400)
    horas, resto = divmod(resto, 3600)
    mins, segs = divmod(resto, 60)
    partes = []
    if dias:
        partes.append(f"{dias} día{'s' if dias != 1 else ''}")
    if horas:
        partes.append(f"{horas} h")
    if mins:
        partes.append(f"{mins} min")
    if segs and not partes:
        partes.append(f"{segs} s")
    if not partes:
        partes.append("0 s")
    return " ".join(partes)
