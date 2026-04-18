# -*- coding: utf-8 -*-
"""
Modelos ORM: Turno, Trabajo, Control, FotoTrabajo.
Relaciones: Turno 1—N Trabajo; Trabajo 1—N Control; Trabajo 1—N FotoTrabajo.
"""
from datetime import datetime
from typing import Optional

from app.extensions import db


class Usuario(db.Model):
    """Usuario del sistema: supervisor (gestiona admins) o administrador."""

    __tablename__ = "ing_usuarios"

    ROL_SUPERVISOR = "supervisor"
    ROL_ADMINISTRADOR = "administrador"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    nombre = db.Column(db.String(120), nullable=False)
    rol = db.Column(db.String(32), nullable=False, default=ROL_ADMINISTRADOR)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self, include_sensitive=False):
        d = {
            "id": self.id,
            "username": self.username,
            "nombre": self.nombre,
            "rol": self.rol,
            "activo": self.activo,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }
        if include_sensitive:
            d["password_hash"] = self.password_hash
        return d


class Turno(db.Model):
    """Turno de trabajo en el taller (mañana / tarde / noche u otro nombre)."""

    __tablename__ = "ing_turnos"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)  # ej. "Mañana A"
    fecha = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    notas = db.Column(db.Text)
    activo = db.Column(db.Boolean, default=False, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    trabajos = db.relationship(
        "Trabajo",
        backref="turno",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "notas": self.notas,
            "activo": self.activo,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }


class Mecanico(db.Model):
    """Mecánico asignado a un turno (cuadrilla)."""

    __tablename__ = "ing_mecanicos"

    id = db.Column(db.Integer, primary_key=True)
    turno_id = db.Column(
        db.Integer, db.ForeignKey("ing_turnos.id", ondelete="CASCADE"), nullable=False
    )
    nombre = db.Column(db.String(120), nullable=False)
    notas = db.Column(db.Text)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "turno_id": self.turno_id,
            "nombre": self.nombre,
            "notas": self.notas,
            "activo": self.activo,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }


class Ayudante(db.Model):
    """Ayudante asignado a un turno."""

    __tablename__ = "ing_ayudantes"

    id = db.Column(db.Integer, primary_key=True)
    turno_id = db.Column(
        db.Integer, db.ForeignKey("ing_turnos.id", ondelete="CASCADE"), nullable=False
    )
    nombre = db.Column(db.String(120), nullable=False)
    notas = db.Column(db.Text)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "turno_id": self.turno_id,
            "nombre": self.nombre,
            "notas": self.notas,
            "activo": self.activo,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }


class Trabajo(db.Model):
    """Orden de trabajo sobre un equipo."""

    __tablename__ = "ing_trabajos"

    ESTADO_PENDIENTE = "pendiente"
    ESTADO_EN_PROCESO = "en_proceso"
    ESTADO_FINALIZADO = "finalizado"

    id = db.Column(db.Integer, primary_key=True)
    turno_id = db.Column(db.Integer, db.ForeignKey("ing_turnos.id"), nullable=False)
    equipo_nombre = db.Column(db.String(200), nullable=False)
    descripcion = db.Column(db.Text)
    estado = db.Column(
        db.String(32),
        nullable=False,
        default=ESTADO_PENDIENTE,
    )
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    # Momento en que pasó a finalizado (para calcular duración desde creado_en)
    finalizado_en = db.Column(db.DateTime, nullable=True)
    mecanico_id = db.Column(
        db.Integer, db.ForeignKey("ing_mecanicos.id", ondelete="SET NULL"), nullable=True
    )
    ayudante_id = db.Column(
        db.Integer, db.ForeignKey("ing_ayudantes.id", ondelete="SET NULL"), nullable=True
    )

    mecanico = db.relationship("Mecanico", foreign_keys=[mecanico_id])
    ayudante = db.relationship("Ayudante", foreign_keys=[ayudante_id])

    controles = db.relationship(
        "Control",
        backref="trabajo",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    fotos = db.relationship(
        "FotoTrabajo",
        backref="trabajo",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def duracion_timedelta(self):
        """Tiempo entre registro y cierre, solo si está finalizado y hay fechas."""
        if (
            self.estado != self.ESTADO_FINALIZADO
            or not self.finalizado_en
            or not self.creado_en
        ):
            return None
        return self.finalizado_en - self.creado_en

    def duracion_resumen(self) -> Optional[str]:
        from app.trabajo_utils import humanizar_duracion

        d = self.duracion_timedelta()
        return humanizar_duracion(d) if d is not None else None

    def to_dict(self, include_counts=False):
        d = {
            "id": self.id,
            "turno_id": self.turno_id,
            "equipo_nombre": self.equipo_nombre,
            "descripcion": self.descripcion,
            "estado": self.estado,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
            "actualizado_en": self.actualizado_en.isoformat()
            if self.actualizado_en
            else None,
            "finalizado_en": self.finalizado_en.isoformat()
            if self.finalizado_en
            else None,
            "duracion_texto": self.duracion_resumen(),
            "mecanico_id": self.mecanico_id,
            "ayudante_id": self.ayudante_id,
            "mecanico_nombre": self.mecanico.nombre if self.mecanico else None,
            "ayudante_nombre": self.ayudante.nombre if self.ayudante else None,
        }
        if include_counts:
            d["num_controles"] = self.controles.count()
            d["num_fotos"] = self.fotos.count()
        return d


class Control(db.Model):
    """Registro de control / medición asociado a un trabajo."""

    __tablename__ = "ing_controles"

    id = db.Column(db.Integer, primary_key=True)
    trabajo_id = db.Column(db.Integer, db.ForeignKey("ing_trabajos.id"), nullable=False)
    tipo = db.Column(db.String(120), nullable=False)  # ej. "Presión", "Vibración"
    valor = db.Column(db.String(200))
    notas = db.Column(db.Text)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "trabajo_id": self.trabajo_id,
            "tipo": self.tipo,
            "valor": self.valor,
            "notas": self.notas,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }


class FotoTrabajo(db.Model):
    """Fotografía adjunta a un trabajo (ruta relativa bajo static)."""

    __tablename__ = "ing_fotos_trabajo"

    id = db.Column(db.Integer, primary_key=True)
    trabajo_id = db.Column(db.Integer, db.ForeignKey("ing_trabajos.id"), nullable=False)
    nombre_archivo = db.Column(db.String(255), nullable=False)
    ruta_relativa = db.Column(db.String(500), nullable=False)  # ej. uploads/photos/xxx.jpg
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "trabajo_id": self.trabajo_id,
            "nombre_archivo": self.nombre_archivo,
            "url": f"/static/{self.ruta_relativa}",
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
        }
