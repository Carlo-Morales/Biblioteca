from iniciar import variables_de_la_terminal

CONFIGURACION = ["url_base_de_datos", "clave_secreta"]


def test_avisa_las_variables_de_configuracion_definidas_en_la_terminal():
    terminal = {"URL_BASE_DE_DATOS": "postgresql+psycopg://...", "PATH": "/usr/bin"}
    assert variables_de_la_terminal(CONFIGURACION, terminal) == ["URL_BASE_DE_DATOS"]


def test_sin_variables_de_configuracion_en_la_terminal_no_avisa():
    assert variables_de_la_terminal(CONFIGURACION, {"PATH": "/usr/bin"}) == []


def test_reconoce_la_variable_aunque_este_en_minusculas():
    # pydantic-settings no distingue mayúsculas: también leería esta variable.
    terminal = {"clave_secreta": "otra-clave"}
    assert variables_de_la_terminal(CONFIGURACION, terminal) == ["CLAVE_SECRETA"]
