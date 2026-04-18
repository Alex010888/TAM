# -*- coding: utf-8 -*-
"""
Modelos ORM: Turno, Trabajo, Control, FotoTrabajo.
Relaciones: Turno 1—N Trabajo; Trabajo 1—N Control; Trabajo 1—N FotoTrabajo.
"""
from datetime import datetime
from typing import Optional

from app.extensions import db


class Usuario(db.Model):
    """Usuario del sistema: administrador y supervisor comparten gestión de cuentas y turnos."""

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

    FRANJA_DIURNO = "diurno"
    FRANJA_TARDE = "tarde"
    FRANJA_NOCTURNO = "nocturno"
    FRANJAS_VALIDAS = (FRANJA_DIURNO, FRANJA_TARDE, FRANJA_NOCTURNO)

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)  # ej. "Mañana A"
    fecha = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    notas = db.Column(db.Text)
    activo = db.Column(db.Boolean, default=False, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    # Responsable de supervisión en planta para este turno (informes)
    supervisor_turno = db.Column(db.String(200), nullable=True)
    # Jornada del turno: diurno (mañana/día), tarde, nocturno — informes y estadísticas
    franja = db.Column(db.String(20), nullable=True)

    trabajos = db.relationship(
        "Trabajo",
        backref="turno",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    turno_supervisores = db.relationship(
        "TurnoSupervisor",
        back_populates="turno",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    def _inferir_franja_desde_texto(self) -> Optional[str]:
        """Si no hay `franja` guardada, deduce por nombre/notas (palabras clave en español)."""
        blob = f"{self.nombre or ''} {(self.notas or '')}".lower()
        if any(
            k in blob
            for k in (
                "nocturn",
                "noche",
                "noches",
                "night",
                "3er turno",
                "tercer turno",
            )
        ):
            return self.FRANJA_NOCTURNO
        if any(
            k in blob
            for k in (
                "tarde",
                "vespert",
                "vespertino",
            )
        ):
            return self.FRANJA_TARDE
        if any(
            k in blob
            for k in (
                "diurn",
                "mañana",
                "manana",
                "matut",
                "día",
                "dia ",
                "dia-",
                "morning",
                "matinal",
            )
        ):
            return self.FRANJA_DIURNO
        return None

    @property
    def franja_resuelta(self) -> Optional[str]:
        f = (self.franja or "").strip().lower()
        if f in self.FRANJAS_VALIDAS:
            return f
        return self._inferir_franja_desde_texto()

    @property
    def franja_etiqueta(self) -> str:
        r = self.franja_resuelta
        return {
            self.FRANJA_DIURNO: "Diurno",
            self.FRANJA_TARDE: "Tarde",
            self.FRANJA_NOCTURNO: "Nocturno",
        }.get(r or "", "Sin clasificar")

    @property
    def franja_badge_class(self) -> str:
        r = self.franja_resuelta
        return {
            self.FRANJA_DIURNO: "bg-warning text-dark",
            self.FRANJA_TARDE: "bg-info text-dark",
            self.FRANJA_NOCTURNO: "bg-dark text-white border border-secondary",
        }.get(r or "", "bg-secondary")

    @property
    def franja_icono(self) -> str:
        r = self.franja_resuelta
        return {
            self.FRANJA_DIURNO: "fa-sun",
            self.FRANJA_TARDE: "fa-cloud-sun",
            self.FRANJA_NOCTURNO: "fa-moon",
        }.get(r or "", "fa-clock")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "notas": self.notas,
            "activo": self.activo,
            "creado_en": self.creado_en.isoformat() if self.creado_en else None,
            "supervisor_turno": self.supervisor_turno,
            "franja": self.franja,
            "franja_etiqueta": self.franja_etiqueta,
            "franja_resuelta": self.franja_resuelta,
        }


class TurnoSupervisor(db.Model):
    """Admins/supervisores del sistema asignados como personal de supervisión del turno."""

    __tablename__ = "ing_turno_supervisores"
    __table_args__ = (
        db.UniqueConstraint(
            "turno_id", "usuario_id", name="uq_turno_supervisor_usuario"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    turno_id = db.Column(
        db.Integer, db.ForeignKey("ing_turnos.id", ondelete="CASCADE"), nullable=False
    )
    usuario_id = db.Column(
        db.Integer, db.ForeignKey("ing_usuarios.id", ondelete="CASCADE"), nullable=False
    )
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    turno = db.relationship("Turno", back_populates="turno_supervisores")
    usuario = db.relationship("Usuario", backref="supervisiones_turno")

    def to_dict(self):
        u = self.usuario
        return {
            "id": self.id,
            "turno_id": self.turno_id,
            "usuario_id": self.usuario_id,
            "nombre": u.nombre if u else None,
            "username": u.username if u else None,
            "rol": u.rol if u else None,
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
    """Insumos / materiales usados en la reparación (columnas BD: tipo, valor, notas)."""

    __tablename__ = "ing_controles"

    id = db.Column(db.Integer, primary_key=True)
    trabajo_id = db.Column(db.Integer, db.ForeignKey("ing_trabajos.id"), nullable=False)
    insumo = db.Column("tipo", db.String(120), nullable=False)
    cantidad = db.Column("valor", db.String(200))
    observaciones = db.Column("notas", db.Text)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "trabajo_id": self.trabajo_id,
            "insumo": self.insumo,
            "cantidad": self.cantidad,
            "observaciones": self.observaciones,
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
