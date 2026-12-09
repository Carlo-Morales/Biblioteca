class LibroNoEncontradoError(Exception):
    pass


class ErrorDelProveedorIA(Exception):
    """Gemini no pudo dar la recomendación.

    Lleva el código HTTP con el que debe responder la API (503 si falta la
    API key, 504 si Gemini tardó demasiado, 502 si falló de otra forma) y un
    mensaje en español para la bibliotecaria.
    """

    def __init__(self, codigo: int, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
