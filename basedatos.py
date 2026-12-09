import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# La URL (con usuario y contraseña) se lee de una variable de entorno para no
# dejar credenciales escritas en el código. Ejemplo en la terminal:
#   export URL_BASE_DE_DATOS="postgresql+psycopg://usuario:contraseña@localhost:5432/Inadaptados"
URL_BASE_DE_DATOS = os.environ.get("URL_BASE_DE_DATOS")
if URL_BASE_DE_DATOS is None:
    raise RuntimeError(
        "Falta la variable de entorno URL_BASE_DE_DATOS. "
        "Defínela con: export URL_BASE_DE_DATOS=\"postgresql+psycopg://usuario:contraseña@localhost:5432/Inadaptados\""
    )

motor = create_engine(URL_BASE_DE_DATOS)
Sesion = sessionmaker(bind=motor)


class Base(DeclarativeBase):
    pass

def crear_base_si_no_existe():
    url = make_url(URL_BASE_DE_DATOS)
    nombre = url.database

    # CREATE DATABASE no puede ejecutarse dentro de una transacción, por eso AUTOCOMMIT.
    # isolation_level es una opción del motor (create_engine), no de la URL.
    motor_admin = create_engine(
        url.set(database = "postgres"), isolation_level = "AUTOCOMMIT"
    )

    with motor_admin.connect() as conexion:
        # Los parámetros van en execute(), no en text().
        existe = conexion.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"), {"nombre": nombre}
        ).scalar()
        if not existe:
            conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
            print(f"Base de datos creada: {nombre}")

    motor_admin.dispose()


def obtener_sesion():
    sesion = Sesion();
    try:
        yield sesion
    finally:
        sesion.close()