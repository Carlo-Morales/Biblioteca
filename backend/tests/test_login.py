from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.config import configuracion
from app.seguridad import ALGORITMO

CORREO_BIBLIOTECARIA = configuracion.correo_bibliotecaria


def test_login_correcto_devuelve_access_token(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "username": CORREO_BIBLIOTECARIA,
            "password": configuracion.contrasena_bibliotecaria,
        },
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"]


def test_login_con_contrasena_incorrecta_da_401(cliente):
    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": "no-es-esta"}
    )
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "Correo o contraseña incorrectos"}


def test_login_con_correo_que_no_existe_da_401(cliente):
    respuesta = cliente.post(
        "/login", data={"username": "nadie@inadaptados.mx", "password": "lo-que-sea"}
    )
    assert respuesta.status_code == 401


@pytest.mark.parametrize(
    "metodo, ruta",
    [("POST", "/libros"), ("PUT", "/libros/1"), ("DELETE", "/libros/1")],
)
def test_escribir_sin_token_da_401(cliente, metodo, ruta):
    datos = {"nombre": "Sin permiso", "autor_id": 1, "editorial_id": 1}
    cuerpo = None if metodo == "DELETE" else datos
    respuesta = cliente.request(metodo, ruta, json=cuerpo)
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "Falta el token: inicia sesión"}


def test_token_falso_da_401(cliente):
    respuesta = cliente.delete(
        "/libros/1", headers={"Authorization": "Bearer esto-no-es-un-token"}
    )
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "Token inválido o vencido"}


def test_token_vencido_da_401(cliente):
    hace_un_minuto = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode(
        {"sub": CORREO_BIBLIOTECARIA, "exp": hace_un_minuto},
        configuracion.clave_secreta,
        algorithm=ALGORITMO,
    )
    respuesta = cliente.delete(
        "/libros/1", headers={"Authorization": f"Bearer {token}"}
    )
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "Token inválido o vencido"}


def test_leer_no_pide_token(cliente):
    assert cliente.get("/libros").status_code == 200
