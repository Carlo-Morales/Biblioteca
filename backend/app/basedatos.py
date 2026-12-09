from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import configuracion

# alembic.ini vive en biblioteca/backend/, un nivel arriba de este archivo.
ARCHIVO_ALEMBIC = Path(__file__).resolve().parents[1] / "alembic.ini"

motor = create_engine(configuracion.url_base_de_datos)
Sesion = sessionmaker(bind=motor)


class Base(DeclarativeBase):
    pass


def _motor_de_administracion(url: str):
    # CREATE y DROP DATABASE no pueden ejecutarse dentro de una transacción,
    # por eso AUTOCOMMIT. Nos conectamos a "postgres", la base que siempre existe.
    # isolation_level es una opción del motor (create_engine), no de la URL.
    return create_engine(
        make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT"
    )


def crear_base_si_no_existe(url: str) -> None:
    nombre = make_url(url).database
    motor_admin = _motor_de_administracion(url)

    with motor_admin.connect() as conexion:
        # Los parámetros van en execute(), no en text().
        existe = conexion.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"), {"nombre": nombre}
        ).scalar()
        if not existe:
            # Un nombre de base no puede ir como parámetro; quote_identifier lo
            # pone entre comillas y escapa lo que haga falta.
            nombre_seguro = conexion.dialect.identifier_preparer.quote_identifier(nombre)
            conexion.execute(text(f"CREATE DATABASE {nombre_seguro}"))
            print(f"Base de datos creada: {nombre}")

    motor_admin.dispose()


def borrar_base(url: str) -> None:
    nombre = make_url(url).database
    motor_admin = _motor_de_administracion(url)

    with motor_admin.connect() as conexion:
        nombre_seguro = conexion.dialect.identifier_preparer.quote_identifier(nombre)
        # WITH (FORCE) cierra las conexiones abiertas (pgAdmin, una API olvidada),
        # que de otro modo impedirían borrarla.
        conexion.execute(text(f"DROP DATABASE IF EXISTS {nombre_seguro} WITH (FORCE)"))
        print(f"Base de datos borrada: {nombre}")

    motor_admin.dispose()


def aplicar_migraciones(url: str) -> None:
    """Lo mismo que `alembic upgrade head`, pero sobre la base que se indique."""
    configuracion_alembic = Config(ARCHIVO_ALEMBIC)
    # alembic/env.py usa esta URL en lugar de la del .env.
    configuracion_alembic.attributes["url"] = url
    command.upgrade(configuracion_alembic, "head")


def obtener_sesion():
    sesion = Sesion()
    try:
        yield sesion
    finally:
        sesion.close()
