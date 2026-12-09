from datetime import date, timedelta

import pytest

from app.modelos import Autor, Editorial, Libro, Prestamo, Usuario


@pytest.fixture
def pedro_paramo(sesion):
    return sesion.query(Libro).filter_by(nombre="Pedro Páramo").one()


@pytest.fixture
def libro_nuevo(sesion):
    """Datos válidos para crear un libro, con autor y editorial que sí existen."""
    rulfo = sesion.query(Autor).filter_by(nombre="Juan Rulfo").one()
    fce = sesion.query(Editorial).filter_by(nombre="Fondo de Cultura Económica").one()
    return {"nombre": "El gallo de oro", "autor_id": rulfo.id, "editorial_id": fce.id}


def test_ver_libro_existente(cliente, pedro_paramo):
    respuesta = cliente.get(f"/libros/{pedro_paramo.id}")
    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": pedro_paramo.id,
        "nombre": "Pedro Páramo",
        "autor_id": pedro_paramo.autor_id,
        "editorial_id": pedro_paramo.editorial_id,
    }


def test_ver_libro_que_no_existe_da_404(cliente):
    respuesta = cliente.get("/libros/999999")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "No existe un libro con id 999999"}


def test_crear_libro(cliente, encabezados, libro_nuevo):
    respuesta = cliente.post("/libros", json=libro_nuevo, headers=encabezados)
    assert respuesta.status_code == 201
    creado = respuesta.json()
    assert creado["id"] >= 1
    assert creado["nombre"] == "El gallo de oro"
    assert cliente.get(f"/libros/{creado['id']}").status_code == 200


@pytest.mark.parametrize("nombre", ["", "   "])
def test_crear_libro_sin_nombre_da_422(cliente, encabezados, libro_nuevo, nombre):
    respuesta = cliente.post(
        "/libros", json={**libro_nuevo, "nombre": nombre}, headers=encabezados
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", "nombre"]


def test_crear_libro_con_autor_que_no_existe_da_400(cliente, encabezados, libro_nuevo):
    respuesta = cliente.post(
        "/libros", json={**libro_nuevo, "autor_id": 999999}, headers=encabezados
    )
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detail": "No existe un autor con ese id: 999999"}


def test_crear_libro_con_editorial_que_no_existe_da_400(cliente, encabezados, libro_nuevo):
    respuesta = cliente.post(
        "/libros", json={**libro_nuevo, "editorial_id": 999999}, headers=encabezados
    )
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detail": "No existe una editorial con ese id: 999999"}


def test_actualizar_libro(cliente, encabezados, pedro_paramo, libro_nuevo):
    cambios = {**libro_nuevo, "nombre": "Pedro Páramo (edición conmemorativa)"}
    respuesta = cliente.put(
        f"/libros/{pedro_paramo.id}", json=cambios, headers=encabezados
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == pedro_paramo.id
    assert respuesta.json()["nombre"] == "Pedro Páramo (edición conmemorativa)"


def test_actualizar_libro_que_no_existe_da_404(cliente, encabezados, libro_nuevo):
    respuesta = cliente.put("/libros/999999", json=libro_nuevo, headers=encabezados)
    assert respuesta.status_code == 404


def test_borrar_libro(cliente, encabezados, libro_nuevo):
    creado = cliente.post("/libros", json=libro_nuevo, headers=encabezados).json()
    respuesta = cliente.delete(f"/libros/{creado['id']}", headers=encabezados)
    assert respuesta.status_code == 204
    assert cliente.get(f"/libros/{creado['id']}").status_code == 404


def test_borrar_libro_con_prestamos_da_409(cliente, encabezados, sesion, pedro_paramo):
    lectora = Usuario(nombre="Lectora de prueba", edad=20, direccion="Calle 1")
    sesion.add(lectora)
    sesion.flush()
    sesion.add_all(
        [
            Prestamo(
                usuario_id=lectora.id,
                libro_id=pedro_paramo.id,
                fecha_entrega=date.today() + timedelta(days=dias),
            )
            for dias in (7, 14)
        ]
    )
    sesion.flush()

    respuesta = cliente.delete(f"/libros/{pedro_paramo.id}", headers=encabezados)
    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": f"El libro {pedro_paramo.id} tiene 2 préstamos"
    }
