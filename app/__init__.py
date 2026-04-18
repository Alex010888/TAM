# -*- coding: utf-8 -*-
"""Fábrica de aplicación Flask y registro de blueprints."""
import os

from flask import Flask, redirect, render_template, request, session, url_for
from sqlalchemy import case

from config import Config
from app.extensions import db


def _ensure_turno_supervisor_column():
    """Añade supervisor_turno a ing_turnos si falta."""
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    try:
        cols = [c["name"] for c in insp.get_columns("ing_turnos")]
    except Exception:
        return
    if "supervisor_turno" in cols:
        return
    db.session.execute(
        text(
            "ALTER TABLE ing_turnos ADD COLUMN supervisor_turno VARCHAR(200) NULL"
        )
    )
    db.session.commit()


def _ensure_turno_franja_column():
    """Añade franja (diurno/tarde/nocturno) a ing_turnos si falta."""
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    try:
        cols = [c["name"] for c in insp.get_columns("ing_turnos")]
    except Exception:
        return
    if "franja" in cols:
        return
    db.session.execute(
        text("ALTER TABLE ing_turnos ADD COLUMN franja VARCHAR(20) NULL")
    )
    db.session.commit()


def _ensure_trabajo_personal_columns():
    """Añade mecanico_id / ayudante_id si la tabla ya existía sin ellas."""
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    try:
        cols = [c["name"] for c in insp.get_columns("ing_trabajos")]
    except Exception:
        return
    if "mecanico_id" not in cols:
        db.session.execute(
            text("ALTER TABLE ing_trabajos ADD COLUMN mecanico_id INT NULL")
        )
        db.session.commit()
    if "ayudante_id" not in cols:
        db.session.execute(
            text("ALTER TABLE ing_trabajos ADD COLUMN ayudante_id INT NULL")
        )
        db.session.commit()


def _ensure_finalizado_en_column():
    """Añade columna finalizado_en en instalaciones ya existentes."""
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    try:
        cols = [c["name"] for c in insp.get_columns("ing_trabajos")]
    except Exception:
        return
    if "finalizado_en" in cols:
        return
    db.session.execute(
        text("ALTER TABLE ing_trabajos ADD COLUMN finalizado_en DATETIME NULL")
    )
    db.session.commit()
    db.session.execute(
        text(
            "UPDATE ing_trabajos SET finalizado_en = actualizado_en "
            "WHERE estado = 'finalizado' AND finalizado_en IS NULL"
        )
    )
    db.session.commit()


def _ensure_usuario_alex():
    """Crea el supervisor Alex si no existe (contraseña admin123)."""
    from werkzeug.security import generate_password_hash

    from app.models import Usuario

    if Usuario.query.filter_by(username="Alex").first():
        return
    db.session.add(
        Usuario(
            username="Alex",
            nombre="Alex",
            password_hash=generate_password_hash("admin123"),
            rol=Usuario.ROL_SUPERVISOR,
            activo=True,
        )
    )
    db.session.commit()


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    # Carpetas de subida
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    # Blueprints
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.administradores import bp as administradores_bp
    from app.blueprints.personal import bp as personal_bp
    from app.blueprints.turnos import bp as turnos_bp
    from app.blueprints.trabajos import bp as trabajos_bp
    from app.blueprints.controles import bp as controles_bp
    from app.blueprints.fotos import bp as fotos_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(administradores_bp, url_prefix="/administradores")
    app.register_blueprint(personal_bp, url_prefix="/personal")
    app.register_blueprint(turnos_bp, url_prefix="/turnos")
    app.register_blueprint(trabajos_bp, url_prefix="/trabajos")
    app.register_blueprint(controles_bp, url_prefix="/controles")
    app.register_blueprint(fotos_bp, url_prefix="/fotos")

    @app.before_request
    def _requiere_sesion():
        ep = request.endpoint
        if ep is None or ep == "static":
            return
        public = {"auth.login", "auth.logout"}
        if ep in public:
            return
        if not session.get("user_id"):
            return redirect(url_for("auth.login", next=request.path))

    @app.errorhandler(403)
    def _forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.template_filter("duracion_tarea")
    def _filt_duracion_tarea(trabajo):
        if trabajo is None:
            return "—"
        txt = trabajo.duracion_resumen()
        return txt if txt else "—"

    @app.route("/")
    def dashboard():
        """Vista principal tipo app: turno + trabajos del turno activo."""
        from sqlalchemy.orm import joinedload, selectinload

        from app.models import Turno, Trabajo, TurnoSupervisor

        turno_activo = (
            Turno.query.options(
                selectinload(Turno.turno_supervisores).joinedload(TurnoSupervisor.usuario)
            )
            .filter_by(activo=True)
            .order_by(Turno.id.desc())
            .first()
        )
        trabajos = []
        if turno_activo:
            trabajos = (
                Trabajo.query.options(
                    joinedload(Trabajo.mecanico), joinedload(Trabajo.ayudante)
                )
                .filter_by(turno_id=turno_activo.id)
                .order_by(
                    case(
                        (Trabajo.estado == Trabajo.ESTADO_PENDIENTE, 0),
                        (Trabajo.estado == Trabajo.ESTADO_EN_PROCESO, 1),
                        else_=2,
                    ),
                    Trabajo.id.desc(),
                )
                .all()
            )
        return render_template(
            "dashboard.html",
            turno_activo=turno_activo,
            trabajos=trabajos,
        )

    @app.route("/historial")
    def historial():
        from sqlalchemy.orm import joinedload, selectinload

        from app.models import Trabajo, Turno, TurnoSupervisor

        lista = (
            Trabajo.query.options(
                joinedload(Trabajo.mecanico),
                joinedload(Trabajo.ayudante),
                joinedload(Trabajo.turno).selectinload(Turno.turno_supervisores).joinedload(
                    TurnoSupervisor.usuario
                ),
            )
            .order_by(Trabajo.actualizado_en.desc())
            .limit(200)
            .all()
        )
        return render_template("historial.html", trabajos=lista)

    @app.route("/informe")
    def informe():
        from sqlalchemy import desc
        from sqlalchemy.orm import joinedload, selectinload

        from app.models import FotoTrabajo, Trabajo, Turno, TurnoSupervisor

        total_turnos = Turno.query.count()
        total_trabajos = Trabajo.query.count()
        por_estado = {
            "pendiente": Trabajo.query.filter_by(estado=Trabajo.ESTADO_PENDIENTE).count(),
            "en_proceso": Trabajo.query.filter_by(estado=Trabajo.ESTADO_EN_PROCESO).count(),
            "finalizado": Trabajo.query.filter_by(estado=Trabajo.ESTADO_FINALIZADO).count(),
        }
        trabajos_informe = (
            Trabajo.query.options(
                joinedload(Trabajo.turno).selectinload(Turno.turno_supervisores).joinedload(
                    TurnoSupervisor.usuario
                ),
                joinedload(Trabajo.mecanico),
                joinedload(Trabajo.ayudante),
            )
            .order_by(Trabajo.actualizado_en.desc())
            .limit(400)
            .all()
        )
        portada_fotos = {}
        tids = [j.id for j in trabajos_informe]
        if tids:
            for foto in (
                FotoTrabajo.query.filter(FotoTrabajo.trabajo_id.in_(tids))
                .order_by(FotoTrabajo.trabajo_id, desc(FotoTrabajo.creado_en))
                .all()
            ):
                portada_fotos.setdefault(foto.trabajo_id, foto)
        return render_template(
            "informe.html",
            total_turnos=total_turnos,
            total_trabajos=total_trabajos,
            por_estado=por_estado,
            trabajos_informe=trabajos_informe,
            portada_fotos=portada_fotos,
        )

    @app.cli.command("init-db")
    def init_db():
        """Crea tablas en MySQL (requiere base de datos existente)."""
        with app.app_context():
            db.create_all()
            _ensure_finalizado_en_column()
            _ensure_trabajo_personal_columns()
            _ensure_turno_supervisor_column()
            _ensure_turno_franja_column()
            _ensure_usuario_alex()
            print("Tablas creadas correctamente. Usuario supervisor: Alex / admin123")

    @app.cli.command("seed-alex")
    def seed_alex():
        """Idempotente: asegura el usuario supervisor Alex."""
        with app.app_context():
            db.create_all()
            _ensure_finalizado_en_column()
            _ensure_trabajo_personal_columns()
            _ensure_turno_supervisor_column()
            _ensure_turno_franja_column()
            _ensure_usuario_alex()
            print("Usuario Alex listo (supervisor, contraseña admin123).")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Datos de ejemplo: un turno activo y trabajos en distintos estados."""
        from datetime import date, timedelta

        from app.models import (
            Ayudante,
            Mecanico,
            Trabajo,
            Turno,
            TurnoSupervisor,
            Usuario,
        )

        with app.app_context():
            db.create_all()
            _ensure_finalizado_en_column()
            _ensure_trabajo_personal_columns()
            _ensure_turno_supervisor_column()
            _ensure_turno_franja_column()
            if Turno.query.first():
                print("Ya existen datos. Omitiendo seed.")
                return
            t = Turno(
                nombre="Mañana — Línea evaporación",
                fecha=date.today(),
                notas="Turno demo",
                supervisor_turno="Ing. Roberto Méndez",
                franja=Turno.FRANJA_DIURNO,
                activo=True,
            )
            db.session.add(t)
            db.session.flush()
            me = Mecanico(turno_id=t.id, nombre="Carlos Rivas", activo=True)
            ay = Ayudante(turno_id=t.id, nombre="Luis Pérez", activo=True)
            db.session.add_all([me, ay])
            db.session.flush()
            w1 = Trabajo(
                turno_id=t.id,
                equipo_nombre="Molino #3",
                descripcion="Revisión rodamiento lado libre",
                estado=Trabajo.ESTADO_EN_PROCESO,
                mecanico_id=me.id,
                ayudante_id=ay.id,
            )
            w2 = Trabajo(
                turno_id=t.id,
                equipo_nombre="Bomba imbibición",
                descripcion="Fuga sello mecánico",
                estado=Trabajo.ESTADO_PENDIENTE,
            )
            w3 = Trabajo(
                turno_id=t.id,
                equipo_nombre="Turbo generador TG-1",
                descripcion="Ronda preventiva completada",
                estado=Trabajo.ESTADO_FINALIZADO,
            )
            db.session.add_all([w1, w2, w3])
            db.session.flush()
            if w3.creado_en:
                w3.finalizado_en = w3.creado_en + timedelta(hours=2, minutes=35)
            alex = Usuario.query.filter_by(username="Alex").first()
            if alex:
                db.session.add(TurnoSupervisor(turno_id=t.id, usuario_id=alex.id))
            db.session.commit()
            print("Seed demo insertado.")

    return app
