from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Este archivo vive en biblioteca/backend/app/: tres niveles arriba está la raíz,
# donde va el .env. Con una ruta absoluta el .env se encuentra aunque el
# programa se corra desde otra carpeta.
RAIZ_DEL_PROYECTO = Path(__file__).resolve().parents[2]


class Configuracion(BaseSettings):
    """Toda la configuración del proyecto, leída del .env de la raíz.

    En el .env los nombres van en mayúsculas (URL_BASE_DE_DATOS) y aquí en
    snake_case: pydantic-settings no distingue mayúsculas de minúsculas.
    Si una variable también está definida en la terminal, esa gana sobre el .env.
    """

    model_config = SettingsConfigDict(
        env_file=RAIZ_DEL_PROYECTO / ".env", env_file_encoding="utf-8"
    )

    url_base_de_datos: str
    url_base_de_pruebas: str
    # Con una clave corta (o vacía) cualquiera podría fabricar tokens válidos.
    clave_secreta: str = Field(min_length=32)
    minutos_vigencia: int = Field(default=30, ge=1)
    correo_bibliotecaria: str
    contrasena_bibliotecaria: str


configuracion = Configuracion()
