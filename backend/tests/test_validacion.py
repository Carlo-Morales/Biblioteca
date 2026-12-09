import pytest

from app.validacion import traducir_error

LIBRO_VALIDO = {"nombre": "El gallo de oro", "autor_id": 1, "editorial_id": 1}


@pytest.mark.parametrize(
    "cambios, campo, mensaje",
    [
        ({"nombre": ""}, "nombre", "No puede quedar vacío"),
        ({"nombre": "   "}, "nombre", "El nombre no puede ser solo espacios"),
        ({"nombre": "x" * 201}, "nombre", "Debe tener como máximo 200 caracteres"),
        ({"nombre": 123}, "nombre", "Debe ser texto"),
        ({"autor_id": 0}, "autor_id", "Debe ser mayor o igual a 1"),
        ({"autor_id": "abc"}, "autor_id", "Debe ser un número entero"),
        ({"autor_id": 1.5}, "autor_id", "Debe ser un número entero, sin decimales"),
        ({"autor_id": None}, "autor_id", "Debe ser un número entero"),
    ],
)
def test_libro_invalido_explica_el_error_en_espanol(
    cliente, encabezados, cambios, campo, mensaje
):
    respuesta = cliente.post(
        "/libros", json={**LIBRO_VALIDO, **cambios}, headers=encabezados
    )
    assert respuesta.status_code == 422
    [error] = respuesta.json()["detail"]  # exactamente un error
    assert error["loc"] == ["body", campo]
    assert error["msg"] == mensaje


# Compara el error completo: así también revisa que solo traiga type, loc y msg
# (la API ya no devuelve "input", que repetía lo que mandó el cliente).
def test_campo_faltante_es_obligatorio(cliente, encabezados):
    respuesta = cliente.post(
        "/libros", json={"nombre": "X", "autor_id": 1}, headers=encabezados
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"] == [
        {"type": "missing", "loc": ["body", "editorial_id"], "msg": "Este campo es obligatorio"}
    ]


@pytest.mark.parametrize(
    "cuerpo, mensaje",
    [
        ([], "Debe ser un objeto JSON"),
        (None, "Este campo es obligatorio"),
    ],
)
def test_cuerpo_que_no_es_un_libro(cliente, encabezados, cuerpo, mensaje):
    respuesta = cliente.post("/libros", json=cuerpo, headers=encabezados)
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["msg"] == mensaje


def test_json_roto(cliente, encabezados):
    respuesta = cliente.post(
        "/libros",
        content=b'{"nombre": ',
        headers={**encabezados, "content-type": "application/json"},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["msg"] == "El cuerpo no es un JSON válido"


@pytest.mark.parametrize(
    "parametros, campo, mensaje",
    [
        ({"limit": 0}, "limit", "Debe ser mayor o igual a 1"),
        ({"limit": 101}, "limit", "Debe ser menor o igual a 100"),
        ({"skip": -1}, "skip", "Debe ser mayor o igual a 0"),
        ({"autor_id": "abc"}, "autor_id", "Debe ser un número entero"),
    ],
)
def test_tanda_invalida_explica_el_error_en_espanol(cliente, parametros, campo, mensaje):
    respuesta = cliente.get("/libros", params=parametros)
    assert respuesta.status_code == 422
    error = respuesta.json()["detail"][0]
    assert error["loc"] == ["query", campo]
    assert error["msg"] == mensaje


def test_id_de_libro_que_no_es_numero(cliente):
    error = cliente.get("/libros/abc").json()["detail"][0]
    assert error["loc"] == ["path", "libro_id"]
    assert error["msg"] == "Debe ser un número entero"


def test_login_sin_campos(cliente):
    respuesta = cliente.post("/login", data={})
    assert respuesta.status_code == 422
    assert [(error["loc"], error["msg"]) for error in respuesta.json()["detail"]] == [
        (["body", "username"], "Este campo es obligatorio"),
        (["body", "password"], "Este campo es obligatorio"),
    ]


def test_error_sin_traduccion_conserva_el_mensaje_original():
    # Un tipo que todavía no traducimos: mejor el mensaje en inglés que ninguno.
    error = {"type": "tipo_nuevo", "loc": ("body", "x"), "msg": "Original message"}
    assert traducir_error(error) == "Original message"
