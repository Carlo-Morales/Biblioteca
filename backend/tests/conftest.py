import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import ia
from app.api import app
from app.basedatos import aplicar_migraciones, crear_base_si_no_existe, obtener_sesion
from app.config import configuracion
from semilla import sembrar_si_esta_vacia


@pytest.fixture(autouse=True)
def sin_gemini(monkeypatch):
    """Ninguna prueba llama a Gemini de verdad ni gasta créditos.

    autouse=True la aplica a todas las pruebas sin pedirla. Borra la key
    aunque el .env tenga una real, y si algo intentara crear el cliente de
    Gemini, la prueba falla en lugar de salir a internet. monkeypatch deshace
    los dos cambios al terminar cada prueba.
    """
    monkeypatch.setattr(configuracion, "gemini_api_key", None)

    def cliente_prohibido(api_key):
        pytest.fail("Una prueba intentó crear el cliente real de Gemini")

    monkeypatch.setattr(ia, "_crear_cliente", cliente_prohibido)


def misma_base(url_a: str, url_b: str) -> bool:
    a, b = make_url(url_a), make_url(url_b)
    return (a.host, a.port, a.database) == (b.host, b.port, b.database)


@pytest.fixture(scope="session")
def motor_de_pruebas():
    """Prepara la base de pruebas una sola vez por corrida de pytest.

    La crea si no existe, le aplica las migraciones y la siembra si está vacía.
    Así pytest no depende de que alguien haya preparado la base a mano.
    """
    url = configuracion.url_base_de_pruebas
    if misma_base(url, configuracion.url_base_de_datos):
        pytest.exit(
            "URL_BASE_DE_PRUEBAS apunta a la misma base que URL_BASE_DE_DATOS: "
            "las pruebas necesitan una base propia.",
            returncode=1,
        )

    crear_base_si_no_existe(url)
    aplicar_migraciones(url)
    motor = create_engine(url)
    with Session(motor) as sesion:
        sembrar_si_esta_vacia(sesion)

    yield motor
    motor.dispose()


@pytest.fixture
def sesion(motor_de_pruebas):
    """Sesión dentro de una transacción que se deshace al terminar la prueba.

    Así lo que una prueba crea o borra no queda en la base ni afecta a otra.
    Con join_transaction_mode="create_savepoint", los commit() de las rutas
    solo cierran un savepoint y la transacción de afuera sigue abierta.
    """
    conexion = motor_de_pruebas.connect()
    transaccion = conexion.begin()
    sesion = Session(bind=conexion, join_transaction_mode="create_savepoint")
    yield sesion
    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture
def cliente(sesion):
    # La API usará la sesión de la prueba en lugar de abrir una propia.
    def obtener_sesion_de_prueba():
        yield sesion

    app.dependency_overrides[obtener_sesion] = obtener_sesion_de_prueba
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@pytest.fixture
def encabezados(cliente):
    """Encabezado Authorization con un token real de la bibliotecaria sembrada."""
    respuesta = cliente.post(
        "/login",
        data={
            "username": configuracion.correo_bibliotecaria,
            "password": configuracion.contrasena_bibliotecaria,
        },
    )
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}
