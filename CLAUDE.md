# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

API REST de una biblioteca ("Biblioteca Inadaptados") hecha con FastAPI y SQLAlchemy 2 sobre PostgreSQL. Los lectores consultan libros sin cuenta; una bibliotecaria inicia sesión con JWT para crear, editar y borrar libros.

## Comandos

Con el entorno virtual `.venv` activado. La configuración (URLs de las bases, clave del JWT, cuenta de la bibliotecaria, key y modelo de Gemini) sale del `.env` de la raíz; ver `.env.example`.

- Preparar la base y levantar la API: `python iniciar.py` desde la raíz (`--desde-cero` borra y rehace la base de desarrollo). API en `http://127.0.0.1:8000`, documentación en `/docs`.
- Pruebas: `cd backend` y luego `pytest`; una sola: `pytest tests/test_libros.py::test_crear_libro`. Usan su propia base (`URL_BASE_DE_PRUEBAS`), que `tests/conftest.py` crea, migra y siembra sola.
- Migraciones, desde `backend/`: `alembic upgrade head`; nueva: `alembic revision --autogenerate -m "descripción"`.
- Dependencias: `backend/requirements.txt` tiene las versiones exactas del `.venv` (`pip freeze`).

## Arquitectura

El código vive en `backend/app/` (paquete `app`, imports absolutos `from app.x import y`); `backend/` es la carpeta de trabajo de pytest, Alembic y uvicorn (`app.api:app`).

- `config.py` define `Configuracion` (pydantic-settings) y la instancia `configuracion`, que lee el `.env` de la raíz con ruta absoluta. Las variables de la terminal ganan sobre el `.env`.
- `basedatos.py` crea el motor, la fábrica `Sesion`, la clase `Base` y la dependencia `obtener_sesion`; también las utilidades que usan `iniciar.py` y `conftest.py`: crear o borrar una base y `aplicar_migraciones(url)`.
- `modelos.py` define las tablas: `Autor` y `Editorial` tienen muchos `Libro`; `Usuario` y `Libro` se unen por `Prestamo` (con fechas); `Bibliotecario` guarda el correo y el hash bcrypt.
- `catalogo.py` (`Catalogo`) es la capa de lógica sobre la sesión; lanza `LibroNoEncontradoError` (`excepciones.py`) y `api.py` la convierte en `404`.
- `esquemas.py` tiene los modelos de Pydantic de entrada y salida.
- `validacion.py` sustituye la respuesta `422` de FastAPI: traduce cada error por su `type` (diccionario `MENSAJES`) y devuelve solo `type`, `loc` y `msg`. Si una regla de validación nueva produce otro `type`, agrégalo ahí y al contrato.
- `seguridad.py` hashea con bcrypt, firma tokens JWT (`python-jose`) y expone `bibliotecario_actual`, que las rutas de escritura piden con `dependencies=[Depends(bibliotecario_actual)]`.
- `ia.py` es lo único que habla con Gemini (SDK `google-genai`, `client.models.generate_content` con `response_schema`). `recomendar(gusto, libros)` convierte cualquier error de la librería en `ErrorDelProveedorIA` con su código: `503` sin key, `504` si se agota el tiempo y `502` lo demás. `api.py` la recibe por la dependencia `obtener_recomendador` y descarta los `libro_id` que no están en el catálogo. No se usa la Interactions API porque sus errores no son parte de la superficie pública del SDK.
- `alembic/env.py` migra la base del `.env`, o la que se le pase desde Python en `config.attributes["url"]` (así migra `conftest.py` la base de pruebas).
- `backend/semilla.py` siembra el catálogo de ejemplo y a la bibliotecaria solo si la base está vacía.
- En las pruebas, cada una corre en una transacción que se deshace al final (`join_transaction_mode="create_savepoint"`), y `obtener_sesion` se sustituye con `app.dependency_overrides`. El fixture `sin_gemini` (`autouse`) borra la key de Gemini y hace fallar cualquier prueba que intente crear el cliente real; para probar la ruta se sustituye `obtener_recomendador`.
- `docs/contrato-api.md` es el contrato de la API para el front; si cambia una ruta o un mensaje, actualízalo y vuelve a pegarlo en `docs/prompt-front-claude-design.md`, que tiene una copia (paso 1, para Claude Design) y el prompt para implementar el diseño (paso 2, para Claude Code).

## Reglas del proyecto

- Proyecto escolar del curso de POO de Instituto Inadaptados: la API de una biblioteca con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. Python 3.14 en Windows.
- Todo el código, los nombres y los mensajes van en español y en `snake_case`. Excepción: los nombres que obliga un estándar (`access_token`, `token_type`, `username`, `password`).
- El esquema de la base solo cambia con migraciones de Alembic. Nunca `Base.metadata.create_all`.
- Ningún secreto en el código: la URL de la base, la clave del JWT, la contraseña de la bibliotecaria y la key de Gemini viven en `.env`, y `.env` nunca se sube a git.
- Ninguna prueba llama a Gemini de verdad ni necesita la key: `pytest` corre sin internet y sin gastar créditos.
- No hay Node ni npm en este proyecto. El front es HTML, CSS y JavaScript sin build, servido por FastAPI.
- Antes de dar algo por terminado, corre `pytest` y enséñame el resultado. Si una prueba falla, no la borres ni la debilites: arregla el código o pregúntame.
- Al terminar cada tarea, dime qué archivos tocaste y por qué, en máximo cinco viñetas.
