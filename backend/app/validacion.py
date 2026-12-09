from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

# Mensaje en español para cada "type" de error de Pydantic que puede producir
# esta API. Las llaves {ge}, {le}, {max_length} se llenan con el "ctx" del error.
MENSAJES = {
    "missing": "Este campo es obligatorio",
    "string_type": "Debe ser texto",
    "string_too_long": "Debe tener como máximo {max_length} caracteres",
    "int_type": "Debe ser un número entero",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero, sin decimales",
    "greater_than_equal": "Debe ser mayor o igual a {ge}",
    "less_than_equal": "Debe ser menor o igual a {le}",
    "model_attributes_type": "Debe ser un objeto JSON",
    "json_invalid": "El cuerpo no es un JSON válido",
}


def traducir_error(error: dict) -> str:
    tipo = error["type"]
    contexto = error.get("ctx", {})

    if tipo == "value_error":
        # Viene de un field_validator nuestro: su texto ya está en español.
        # (El "msg" original le antepone "Value error, ").
        return str(contexto["error"])
    if tipo == "string_too_short":
        minimo = contexto["min_length"]
        if minimo == 1:
            return "No puede quedar vacío"
        return f"Debe tener al menos {minimo} caracteres"

    plantilla = MENSAJES.get(tipo)
    if plantilla is None:
        # Un tipo que todavía no traducimos: mejor el mensaje original que ninguno.
        return error["msg"]
    return plantilla.format(**contexto)


def responder_datos_invalidos(
    peticion: Request, error: RequestValidationError
) -> JSONResponse:
    """Sustituye la respuesta 422 de FastAPI por una con mensajes en español.

    Conserva "type" y "loc" (dónde está el error) y deja fuera "input" y "ctx":
    el front no los necesita y "input" repetía lo que mandó el cliente.
    """
    detalle = [
        {"type": e["type"], "loc": list(e["loc"]), "msg": traducir_error(e)}
        for e in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detalle})
