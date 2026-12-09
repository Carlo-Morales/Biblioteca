# Biblioteca Inadaptados

API de una biblioteca escolar, hecha en el curso de Programación Orientada a Objetos de Instituto Inadaptados. Cualquiera puede consultar el catálogo de libros sin cuenta; la bibliotecaria inicia sesión (JWT) para dar de alta, editar y dar de baja libros.

Está hecha con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. El front (HTML, CSS y JavaScript sin build) todavía está en diseño: por ahora `http://127.0.0.1:8000/` responde 404 y la API se prueba desde `/docs`.

## Requisitos

- Python 3.14
- PostgreSQL (con su servidor encendido y la contraseña del usuario `postgres` a la mano)
- Git

## Instalación

1. Clona el repositorio y entra a su carpeta: `git clone https://github.com/Carlo-Morales/Biblioteca.git` y luego `cd Biblioteca`
2. Crea y activa un entorno virtual:
   - Windows: `python -m venv .venv` y luego `.venv\Scripts\activate`
   - macOS y Linux: `python3 -m venv .venv` y luego `source .venv/bin/activate`
3. Instala las dependencias: `pip install -r backend/requirements.txt`
4. Crea tu `.env`: corre `python iniciar.py` una vez (lo copia de `.env.example`) y cambia cada `CAMBIA_ESTO`. Para la `CLAVE_SECRETA` genera una con `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Cómo correrlo

```
python iniciar.py
```

Crea la base si no existe, le aplica las migraciones (`alembic upgrade head`), la siembra si está vacía y levanta la API en http://127.0.0.1:8000 (documentación en http://127.0.0.1:8000/docs). Se apaga con `Ctrl+C`.

Para borrar la base de desarrollo y empezar de nuevo (pide confirmación):

```
python iniciar.py --desde-cero
```

## Cómo probarlo

En otra terminal, con el entorno virtual activado:

```
cd backend
pytest
```

Las pruebas usan su propia base (`URL_BASE_DE_PRUEBAS`): la crean, la migran y la siembran solas, y cada prueba deshace lo que escribe. No hace falta tener la API encendida ni preparar nada a mano.

## Estructura

```
Biblioteca/
├── iniciar.py          prepara la base y levanta la API
├── .env.example        plantilla de la configuración (el .env real no se sube)
├── docs/               contrato de la API y prompts del front
└── backend/
    ├── app/            la API: rutas, modelos, esquemas, seguridad y configuración
    ├── alembic/        migraciones de la base de datos
    ├── tests/          pruebas de pytest
    ├── semilla.py      libros de ejemplo y la cuenta de la bibliotecaria
    └── requirements.txt
```

## Documentación

- [Contrato de la API](docs/contrato-api.md): cada endpoint, qué recibe, qué devuelve y cada error con su mensaje exacto.
- [Prompts del front](docs/prompt-front-claude-design.md): el de Claude Design para diseñarlo y el de Claude Code para implementarlo.
- Con la API encendida, http://127.0.0.1:8000/docs permite probar cada ruta, y `/openapi.json` da el esquema completo.

## Variables del `.env`

| Variable | Para qué sirve | Ejemplo |
| --- | --- | --- |
| `URL_BASE_DE_DATOS` | Base de desarrollo que usa la API | `postgresql+psycopg://postgres:contraseña@localhost:5432/biblioteca` |
| `URL_BASE_DE_PRUEBAS` | Base que usa pytest; debe ser distinta a la anterior | `postgresql+psycopg://postgres:contraseña@localhost:5432/biblioteca_pruebas` |
| `CLAVE_SECRETA` | Firma los tokens JWT; aleatoria y de 32 caracteres o más | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `MINUTOS_VIGENCIA` | Minutos que dura un token antes de vencer | `30` |
| `CORREO_BIBLIOTECARIA` | Correo de la bibliotecaria que crea la semilla | `ximena@inadaptados.mx` |
| `CONTRASENA_BIBLIOTECARIA` | Su contraseña (en la base solo se guarda el hash bcrypt) | `una-contraseña-larga` |

Si una variable con el mismo nombre está definida en tu terminal, esa gana sobre la del `.env`; `iniciar.py` te avisa cuando pasa.
