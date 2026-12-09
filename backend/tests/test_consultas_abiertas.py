from app.modelos import Autor, Editorial


def test_salud(cliente):
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"mensaje": "biblioteca Inadaptados, en línea"}


def test_listar_autores_sin_token_y_ordenados_por_id(cliente, sesion):
    esperados = [
        {"id": autor.id, "nombre": autor.nombre}
        for autor in sesion.query(Autor).order_by(Autor.id)
    ]
    respuesta = cliente.get("/autores")
    assert respuesta.status_code == 200
    assert respuesta.json() == esperados
    assert {"id": esperados[0]["id"], "nombre": "Juan Rulfo"} in respuesta.json()


def test_listar_editoriales_sin_token_y_ordenadas_por_id(cliente, sesion):
    esperadas = [
        {"id": editorial.id, "nombre": editorial.nombre}
        for editorial in sesion.query(Editorial).order_by(Editorial.id)
    ]
    respuesta = cliente.get("/editoriales")
    assert respuesta.status_code == 200
    assert respuesta.json() == esperadas
    nombres = [editorial["nombre"] for editorial in respuesta.json()]
    assert "Fondo de Cultura Económica" in nombres
