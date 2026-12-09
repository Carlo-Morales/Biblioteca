"""Pruebas del Recomendador del mostrador.

Ninguna sale a internet ni gasta créditos: las de la ruta sustituyen a
recomendar por un recomendador falso, y las de ia.py sustituyen el cliente de
Gemini por uno falso. Además, conftest.py (fixture sin_gemini) borra la key en
todas las pruebas.
"""

from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors
from pydantic import SecretStr

from app import ia
from app.api import app, obtener_recomendador
from app.config import configuracion
from app.excepciones import ErrorDelProveedorIA
from app.ia import LibroParaRecomendar, Recomendacion, RespuestaDelModelo
from app.modelos import Autor, Editorial, Libro, Prestamo

GUSTO = "le gustó Pedro Páramo, quiere algo corto y mexicano"
MENSAJE_502 = "Gemini no pudo dar una recomendación; intenta de nuevo"
MENSAJE_503 = "El recomendador no está configurado: falta la API key de Gemini"
MENSAJE_504 = "Gemini tardó demasiado en responder; intenta de nuevo"


class RecomendadorFalso:
    """Ocupa el lugar de recomendar: contesta lo que le digamos y anota cómo lo llamaron."""

    def __init__(self, respuesta=None, error=None):
        self.respuesta = respuesta or []
        self.error = error
        self.llamadas = []

    def __call__(self, gusto, libros):
        self.llamadas.append({"gusto": gusto, "libros": libros})
        if self.error is not None:
            raise self.error
        return self.respuesta


@pytest.fixture
def usar_recomendador(cliente):
    """Pone un RecomendadorFalso en lugar del real; el fixture cliente lo quita al final."""

    def instalar(falso):
        app.dependency_overrides[obtener_recomendador] = lambda: falso
        return falso

    return instalar


@pytest.fixture
def libros_sembrados(sesion):
    return {libro.nombre: libro for libro in sesion.query(Libro).all()}


# --- La ruta POST /recomendaciones ---------------------------------------


def test_sin_token_da_401(cliente, usar_recomendador):
    falso = usar_recomendador(RecomendadorFalso())
    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO})
    assert respuesta.status_code == 401
    assert falso.llamadas == []


def test_descarta_libros_inventados(cliente, encabezados, usar_recomendador, libros_sembrados):
    pedro_paramo = libros_sembrados["Pedro Páramo"]
    falso = usar_recomendador(
        RecomendadorFalso(
            respuesta=[
                Recomendacion(libro_id=pedro_paramo.id, motivo="Es la novela corta de Rulfo."),
                Recomendacion(libro_id=999999, motivo="Un libro que el modelo inventó."),
            ]
        )
    )

    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO}, headers=encabezados)

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "libro_id": pedro_paramo.id,
            "nombre": "Pedro Páramo",
            "motivo": "Es la novela corta de Rulfo.",
        }
    ]
    # El recomendador recibió el gusto y el catálogo con autor y editorial.
    llamada = falso.llamadas[0]
    assert llamada["gusto"] == GUSTO
    assert LibroParaRecomendar(
        id=pedro_paramo.id,
        nombre="Pedro Páramo",
        autor="Juan Rulfo",
        editorial=pedro_paramo.editorial.nombre,
    ) in llamada["libros"]


def test_maximo_tres_sin_repetir(cliente, encabezados, usar_recomendador, sesion):
    # La semilla trae 3 libros; con un cuarto se puede probar el recorte a 3.
    sesion.add(
        Libro(
            nombre="El gallo de oro",
            autor=sesion.query(Autor).filter_by(nombre="Juan Rulfo").one(),
            editorial=sesion.query(Editorial).first(),
        )
    )
    sesion.flush()
    ids = [libro.id for libro in sesion.query(Libro).order_by(Libro.id)]
    assert len(ids) >= 4
    primero, segundo, tercero, cuarto = ids[:4]
    usar_recomendador(
        RecomendadorFalso(
            respuesta=[
                Recomendacion(libro_id=primero, motivo="uno"),
                Recomendacion(libro_id=primero, motivo="uno otra vez"),
                Recomendacion(libro_id=segundo, motivo="dos"),
                Recomendacion(libro_id=tercero, motivo="tres"),
                Recomendacion(libro_id=cuarto, motivo="cuatro"),
            ]
        )
    )

    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO}, headers=encabezados)

    assert respuesta.status_code == 200
    assert [r["libro_id"] for r in respuesta.json()] == [primero, segundo, tercero]


@pytest.mark.parametrize(
    ("codigo", "mensaje"), [(502, MENSAJE_502), (504, MENSAJE_504)]
)
def test_falla_del_proveedor_llega_con_su_codigo_y_mensaje(
    cliente, encabezados, usar_recomendador, codigo, mensaje
):
    usar_recomendador(RecomendadorFalso(error=ErrorDelProveedorIA(codigo, mensaje)))
    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO}, headers=encabezados)
    assert respuesta.status_code == codigo
    assert respuesta.json() == {"detail": mensaje}


def test_sin_api_key_da_503(cliente, encabezados):
    # Aquí corre el recomendar real: como sin_gemini borró la key, responde
    # 503 antes de crear el cliente de Gemini.
    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO}, headers=encabezados)
    assert respuesta.status_code == 503
    assert respuesta.json() == {"detail": MENSAJE_503}


def test_catalogo_vacio_da_404_sin_llamar_al_recomendador(
    cliente, encabezados, usar_recomendador, sesion
):
    # Se borra dentro de la transacción de la prueba, que se deshace al final.
    sesion.query(Prestamo).delete()
    sesion.query(Libro).delete()
    falso = usar_recomendador(RecomendadorFalso())

    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO}, headers=encabezados)

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El catálogo está vacío: no hay libros que recomendar"}
    assert falso.llamadas == []


@pytest.mark.parametrize(
    ("gusto", "mensaje"),
    [
        ("ab", "Debe tener al menos 3 caracteres"),
        ("x" * 301, "Debe tener como máximo 300 caracteres"),
        ("     ", "El gusto no puede ser solo espacios"),
    ],
)
def test_gusto_invalido_da_422(cliente, encabezados, usar_recomendador, gusto, mensaje):
    falso = usar_recomendador(RecomendadorFalso())
    respuesta = cliente.post("/recomendaciones", json={"gusto": gusto}, headers=encabezados)
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["msg"] == mensaje
    assert falso.llamadas == []


# --- La función recomendar de ia.py, con un cliente de Gemini falso --------


class ClienteFalso:
    """Imita lo que recomendar usa de genai.Client: el with y models.generate_content."""

    def __init__(self, texto=None, error=None):
        self.models = self
        self.texto = texto
        self.error = error
        self.peticiones = []

    def __enter__(self):
        return self

    def __exit__(self, *detalles_del_error):
        return False

    def generate_content(self, *, model, contents, config):
        self.peticiones.append({"model": model, "contents": contents, "config": config})
        if self.error is not None:
            raise self.error
        return SimpleNamespace(text=self.texto)


CATALOGO = [
    LibroParaRecomendar(
        id=1, nombre="Pedro Páramo", autor="Juan Rulfo", editorial="Fondo de Cultura Económica"
    )
]


@pytest.fixture
def usar_cliente(monkeypatch):
    """Pone una key de prueba (no es real) y un ClienteFalso en lugar de genai.Client."""
    monkeypatch.setattr(configuracion, "gemini_api_key", SecretStr("key-de-prueba"))

    def instalar(falso):
        monkeypatch.setattr(ia, "_crear_cliente", lambda api_key: falso)
        return falso

    return instalar


def test_recomendar_con_key_vacia_da_503(monkeypatch):
    # Así queda GEMINI_API_KEY en .env.example: vacía.
    monkeypatch.setattr(configuracion, "gemini_api_key", SecretStr("   "))
    with pytest.raises(ErrorDelProveedorIA) as error:
        ia.recomendar(GUSTO, CATALOGO)
    assert (error.value.codigo, error.value.mensaje) == (503, MENSAJE_503)


def test_recomendar_devuelve_las_recomendaciones(usar_cliente):
    falso = usar_cliente(
        ClienteFalso(texto='{"recomendaciones": [{"libro_id": 1, "motivo": "Corta y mexicana."}]}')
    )

    resultado = ia.recomendar(GUSTO, CATALOGO)

    assert resultado == [Recomendacion(libro_id=1, motivo="Corta y mexicana.")]
    peticion = falso.peticiones[0]
    assert peticion["model"] == configuracion.modelo_gemini
    assert "1 | Pedro Páramo | Juan Rulfo | Fondo de Cultura Económica" in peticion["contents"]
    assert f"<gusto>{GUSTO}</gusto>" in peticion["contents"]
    assert peticion["config"].response_mime_type == "application/json"
    assert peticion["config"].response_schema is RespuestaDelModelo


def test_recomendar_timeout_da_504(usar_cliente):
    usar_cliente(ClienteFalso(error=httpx2.ReadTimeout("se agotó el tiempo")))
    with pytest.raises(ErrorDelProveedorIA) as error:
        ia.recomendar(GUSTO, CATALOGO)
    assert (error.value.codigo, error.value.mensaje) == (504, MENSAJE_504)


@pytest.mark.parametrize(
    "error_de_la_libreria",
    [
        errors.ServerError(500, {"error": {"code": 500, "message": "fallo interno"}}),
        errors.ClientError(429, {"error": {"code": 429, "message": "cuota agotada"}}),
        httpx2.ConnectError("sin conexión"),
    ],
    ids=["error_500", "cuota_429", "sin_conexion"],
)
def test_recomendar_error_del_proveedor_da_502(usar_cliente, error_de_la_libreria):
    usar_cliente(ClienteFalso(error=error_de_la_libreria))
    with pytest.raises(ErrorDelProveedorIA) as error:
        ia.recomendar(GUSTO, CATALOGO)
    assert (error.value.codigo, error.value.mensaje) == (502, MENSAJE_502)
    # El error original no se pierde: queda encadenado con "raise ... from".
    assert error.value.__cause__ is error_de_la_libreria


def test_recomendar_respuesta_que_no_es_json_da_502(usar_cliente):
    usar_cliente(ClienteFalso(texto="Te recomiendo Pedro Páramo"))
    with pytest.raises(ErrorDelProveedorIA) as error:
        ia.recomendar(GUSTO, CATALOGO)
    assert (error.value.codigo, error.value.mensaje) == (502, MENSAJE_502)
