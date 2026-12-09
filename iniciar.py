"""Prepara la base de datos y levanta la API de Biblioteca Inadaptados.

Uso (con el entorno virtual activado):
    python iniciar.py               crea, migra y siembra la base si hace falta
    python iniciar.py --desde-cero  borra la base de desarrollo y la rehace

Solo usa Python (rutas con pathlib, nada de comandos de una terminal en
particular), por eso funciona igual en Windows, macOS y Linux.
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CARPETA_BACKEND = RAIZ / "backend"
ARCHIVO_ENV = RAIZ / ".env"
EJEMPLO_ENV = RAIZ / ".env.example"
ANFITRION = "127.0.0.1"
PUERTO = 8000


def leer_argumentos() -> argparse.Namespace:
    lector = argparse.ArgumentParser(description="Prepara la base y levanta la API.")
    lector.add_argument(
        "--desde-cero",
        action="store_true",
        help="borra la base de desarrollo y la vuelve a crear (pide confirmación)",
    )
    return lector.parse_args()


def hay_env() -> bool:
    """Si no hay .env, lo copia del ejemplo y avisa. Devuelve si ya existía."""
    if ARCHIVO_ENV.exists():
        return True
    shutil.copyfile(EJEMPLO_ENV, ARCHIVO_ENV)
    print(f"No había .env: lo copié de .env.example en {ARCHIVO_ENV}")
    print("Revísalo antes de seguir: cambia cada CAMBIA_ESTO (contraseña de")
    print("PostgreSQL, CLAVE_SECRETA y contraseña de la bibliotecaria).")
    print("Después vuelve a correr: python iniciar.py")
    return False


def confirmar_borrado(nombre_base: str) -> bool:
    respuesta = input(
        f'Esto BORRA la base "{nombre_base}" con todos sus datos. '
        'Escribe "si" para continuar: '
    )
    return respuesta.strip().lower() in {"si", "sí"}


def variables_de_la_terminal(nombres, entorno) -> list[str]:
    """De los nombres de configuración, los que también están en la terminal.

    Recibe el entorno como parámetro (en lugar de leer os.environ aquí) para
    poder probarla con un diccionario. Compara sin distinguir mayúsculas,
    igual que pydantic-settings.
    """
    definidas = {nombre.upper() for nombre in entorno}
    return [nombre.upper() for nombre in nombres if nombre.upper() in definidas]


def avisar_variables_de_la_terminal(nombres: list[str]) -> None:
    print("Ojo: estas variables vienen de tu terminal y ganan sobre el .env:")
    for nombre in nombres:
        print(f"  - {nombre}")
    print("Si no quieres usarlas, bórralas (macOS/Linux: unset NOMBRE;")
    print("Windows PowerShell: Remove-Item Env:NOMBRE) y quítalas de tu perfil.")
    print()


def tiene_tablas_sin_alembic(url: str) -> bool:
    """True si la base tiene tablas que no creó Alembic (p. ej. con create_all)."""
    from sqlalchemy import create_engine, inspect

    motor = create_engine(url)
    with motor.connect() as conexion:
        tablas = set(inspect(conexion).get_table_names())
    motor.dispose()
    return bool(tablas) and "alembic_version" not in tablas


def main() -> int:
    argumentos = leer_argumentos()
    if not hay_env():
        return 1

    # El backend se importa hasta aquí porque app.config lee el .env al importarse.
    sys.path.insert(0, str(CARPETA_BACKEND))
    try:
        import uvicorn
        from pydantic import ValidationError
        from sqlalchemy.engine import make_url
        from sqlalchemy.exc import OperationalError
    except ModuleNotFoundError as error:
        print(f"Falta el paquete {error.name}. Activa el entorno virtual e instala")
        print("las dependencias: pip install -r backend/requirements.txt")
        return 1

    try:
        from app.config import Configuracion, configuracion
    except ValidationError as error:
        print(f"Tu .env tiene valores que faltan o no sirven:\n{error}")
        return 1

    # Se avisa antes de tocar la base: con --desde-cero, una URL de la terminal
    # podría apuntar a una base distinta de la que dice tu .env.
    desde_terminal = variables_de_la_terminal(Configuracion.model_fields, os.environ)
    if desde_terminal:
        avisar_variables_de_la_terminal(desde_terminal)

    from app.basedatos import (
        Sesion,
        aplicar_migraciones,
        borrar_base,
        crear_base_si_no_existe,
    )
    from semilla import sembrar_si_esta_vacia

    url = configuracion.url_base_de_datos
    nombre_base = make_url(url).database

    try:
        if argumentos.desde_cero:
            if not confirmar_borrado(nombre_base):
                print("Cancelado: no se borró nada.")
                return 1
            borrar_base(url)

        crear_base_si_no_existe(url)
        if tiene_tablas_sin_alembic(url):
            print(f'La base "{nombre_base}" tiene tablas que no creó Alembic.')
            print("Rehazla con: python iniciar.py --desde-cero")
            return 1

        aplicar_migraciones(url)
        with Sesion() as sesion:
            if sembrar_si_esta_vacia(sesion):
                print(f"Base sembrada. Bibliotecaria: {configuracion.correo_bibliotecaria}")
            else:
                print("La base ya tenía datos: no se sembró nada.")
    except OperationalError as error:
        print(f"No pude conectarme a PostgreSQL:\n{error.orig}")
        print("Revisa que el servidor esté encendido y la URL_BASE_DE_DATOS de tu .env")
        print("(una variable con el mismo nombre en tu terminal gana sobre el .env).")
        return 1

    direccion = f"http://{ANFITRION}:{PUERTO}"
    print()
    print(f"  API:            {direccion}")
    print(f"  Salud:          {direccion}/salud")
    print(f"  Documentación:  {direccion}/docs")
    print(f"  Contrato JSON:  {direccion}/openapi.json")
    print("  Para apagarla:  Ctrl+C")
    print()

    # uvicorn atrapa Ctrl+C y apaga la API con orden; después run() regresa.
    uvicorn.run("app.api:app", host=ANFITRION, port=PUERTO, app_dir=str(CARPETA_BACKEND))
    print("API apagada.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        # Ctrl+C antes de que arranque la API (por ejemplo, en la confirmación).
        print("\nCancelado.")
        sys.exit(1)
