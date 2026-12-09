from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.catalogo import Catalogo
from app.esquemas import (
    AutorLeer,
    EditorialLeer,
    LibroActualizar,
    LibroCrear,
    LibroLeer,
    Token,
)
from app.excepciones import LibroNoEncontradoError
from app.modelos import Autor, Bibliotecario, Editorial, Libro
from app.seguridad import bibliotecario_actual, crear_token, verificar_contrasena
from app.validacion import responder_datos_invalidos

# LLAVE_DE_LA_BIBLIOTECA = "la-llave-para-entrar-a-la-api"

# def revisar_llave(x_api_key: str | None = Header(default = None)):
#     if x_api_key is None:
#         raise HTTPException(status_code=401, detail = "Fatla tu API KEY")
#     if x_api_key != LLAVE_DE_LA_BIBLIOTECA:
#         raise HTTPException(status_code=401, detail="Esa llave es incorrecta")
#     return x_api_key    

app = FastAPI(title="Biblioteca Inadaptados", version = "0.1.1", #dependencies= [Depends(revisar_llave)]
            )
# Los errores 422 salen con mensajes en español (ver app/validacion.py).
app.add_exception_handler(RequestValidationError, responder_datos_invalidos)

def buscar_libro(libro_id : int, sesion : Session) -> Libro:
    try:
        return Catalogo(sesion).buscar(libro_id)
    except LibroNoEncontradoError as error:
        raise HTTPException(status_code = 404, detail = str(error))

def revisar_referencias(datos: LibroCrear, sesion : Session) -> None:
    if sesion.get(Autor, datos.autor_id) is None:
        raise HTTPException(
            status_code = 400, detail = f"No existe un autor con ese id: {datos.autor_id}"
        )
    if sesion.get(Editorial, datos.editorial_id) is None:
        raise HTTPException(
            status_code=400,
            detail = f"No existe una editorial con ese id: {datos.editorial_id}"
        )


# La dirección "/" queda libre para el front; para saber si la API vive, /salud.
@app.get("/salud")
def salud():
    return {"mensaje": "biblioteca Inadaptados, en línea"}

# Autores y editoriales son de solo lectura y abiertos: el front los usa para
# mostrar nombres en lugar de autor_id y editorial_id.
@app.get("/autores", response_model = list[AutorLeer])
def listar_autores(sesion: Annotated[Session, Depends(obtener_sesion)]):
    return sesion.query(Autor).order_by(Autor.id).all()

@app.get("/editoriales", response_model = list[EditorialLeer])
def listar_editoriales(sesion: Annotated[Session, Depends(obtener_sesion)]):
    return sesion.query(Editorial).order_by(Editorial.id).all()

@app.post("/login", response_model=Token)
def login (
    formulario : OAuth2PasswordRequestForm = Depends(),
    sesion : Session = Depends(obtener_sesion)
):
    bibliotecario = sesion.query(Bibliotecario).filter_by(correo = formulario.username).first()
    if bibliotecario is None or not verificar_contrasena(formulario.password, bibliotecario.contrasena_hash):
        raise HTTPException (status_code= 401, detail="Correo o contraseña incorrectos")
    
    return Token(access_token=crear_token(bibliotecario.correo))

@app.get("/libros", response_model = list[LibroLeer])
def listar_libros(
    sesion: Annotated[Session, Depends(obtener_sesion)],
    autor_id : int | None = None,
    skip : Annotated[int, Query(ge = 0)] = 0,
    limit : Annotated[int, Query(ge = 1, le = 100)] = 10,
):
    # Primero se ordena y se filtra, y al final se recorta la tanda: si se
    # recortara antes, una tanda de 10 podría traer menos libros del autor.
    consulta = sesion.query(Libro).order_by(Libro.id)
    if autor_id is not None:
        consulta = consulta.filter_by(autor_id = autor_id)
    return consulta.offset(skip).limit(limit).all()

@app.get("/libros/{libro_id}", response_model = LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
    return buscar_libro(libro_id, sesion)

# Las rutas que escriben exigen el token con dependencies=[...]: la ruta no usa
# a la bibliotecaria, pero bibliotecario_actual responde 401 si no hay sesión.
@app.post(
    "/libros", response_model = LibroLeer, status_code = 201,
    dependencies = [Depends(bibliotecario_actual)],
)
def crear_libro (datos: LibroCrear, sesion : Session = Depends(obtener_sesion)):
    revisar_referencias(datos, sesion)
    return Catalogo(sesion).agregar_libro(**datos.model_dump())

@app.put(
    "/libros/{libro_id}", response_model = LibroLeer, status_code = 200, #status_code = 200 está por defecto, se puede quitar
    dependencies = [Depends(bibliotecario_actual)],
)
def actualizar_libro(libro_id: int, datos:LibroActualizar, sesion: Session = Depends(obtener_sesion)):
    libro = buscar_libro(libro_id, sesion)
    revisar_referencias(datos, sesion)
    for campo, valor in datos.model_dump().items():
        setattr(libro, campo, valor)
    sesion.commit()
    return libro

@app.delete(
    "/libros/{libro_id}", status_code = 204,
    dependencies = [Depends(bibliotecario_actual)],
)
def borrar_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
    libro = buscar_libro(libro_id, sesion)
    if libro.prestamos:
        raise HTTPException (status_code = 409, detail = f"El libro {libro_id} tiene {len(libro.prestamos)} préstamos")
    sesion.delete(libro)
    sesion.commit()
#FastApi: publica la Api
#Uvicorn: Levanta la Api
