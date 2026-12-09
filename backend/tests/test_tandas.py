import pytest

from app.modelos import Autor, Editorial, Libro

LIBROS_DEL_AUTOR = 25


@pytest.fixture
def autor_con_muchos_libros(sesion):
    """Un autor con 25 libros, para tener varias tandas que recorrer."""
    autor = Autor(nombre="Autor de pruebas")
    editorial = Editorial(nombre="Editorial de pruebas")
    sesion.add_all([autor, editorial])
    sesion.flush()
    sesion.add_all(
        Libro(nombre=f"Libro {numero}", autor_id=autor.id, editorial_id=editorial.id)
        for numero in range(1, LIBROS_DEL_AUTOR + 1)
    )
    sesion.flush()
    return autor


def ids(respuesta):
    return [libro["id"] for libro in respuesta.json()]


def test_sin_parametros_trae_10_ordenados_por_id(cliente, autor_con_muchos_libros):
    respuesta = cliente.get("/libros")
    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 10
    assert ids(respuesta) == sorted(ids(respuesta))


def test_tandas_seguidas_no_se_enciman_ni_saltan(cliente, autor_con_muchos_libros):
    todos = ids(cliente.get("/libros", params={"limit": 100}))
    primera = ids(cliente.get("/libros", params={"skip": 0, "limit": 5}))
    segunda = ids(cliente.get("/libros", params={"skip": 5, "limit": 5}))
    assert primera + segunda == todos[:10]


def test_ultima_tanda_trae_menos_que_el_limite(cliente, autor_con_muchos_libros):
    total = len(cliente.get("/libros", params={"limit": 100}).json())
    respuesta = cliente.get("/libros", params={"skip": total - 3, "limit": 10})
    assert len(respuesta.json()) == 3


def test_filtro_por_autor_va_antes_del_recorte(cliente, autor_con_muchos_libros):
    autor_id = autor_con_muchos_libros.id
    primera = cliente.get("/libros", params={"autor_id": autor_id}).json()
    ultima = cliente.get("/libros", params={"autor_id": autor_id, "skip": 20}).json()

    # Si se recortara antes de filtrar, la primera tanda traería libros de otros
    # autores (los sembrados) y no llegaría a 10 del autor.
    assert len(primera) == 10
    assert all(libro["autor_id"] == autor_id for libro in primera)
    assert len(ultima) == LIBROS_DEL_AUTOR - 20


@pytest.mark.parametrize(
    "parametros",
    [{"skip": -1}, {"limit": 0}, {"limit": 101}],
)
def test_tanda_fuera_de_rango_da_422(cliente, parametros):
    assert cliente.get("/libros", params=parametros).status_code == 422
