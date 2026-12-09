from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.config import configuracion
from app.modelos import Bibliotecario

# La clave secreta y los minutos de vigencia vienen del .env (app/config.py):
# quien conozca la clave puede fabricar tokens válidos.
ALGORITMO = "HS256"

# auto_error=False: si no llega el token, el 401 lo armamos nosotros en español
# en lugar del "Not authenticated" que FastAPI manda por defecto.
esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="login", auto_error=False)

def hashear(contrasena: str) -> str:
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()

def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())

def crear_token(correo : str) -> str:
    vence = datetime.now(timezone.utc) + timedelta(minutes= configuracion.minutos_vigencia)
    return jwt.encode(
        {"sub": correo, "exp": vence}, configuracion.clave_secreta, algorithm = ALGORITMO
    )

def no_autorizado(mensaje: str) -> HTTPException:
    # El encabezado WWW-Authenticate le dice al cliente que debe mandar un token Bearer.
    return HTTPException(
        status_code=401, detail=mensaje, headers={"WWW-Authenticate": "Bearer"}
    )

def bibliotecario_actual(
    token : str | None = Depends(esquema_oauth2),
    sesion : Session = Depends(obtener_sesion),
) -> Bibliotecario:
    if token is None:
        raise no_autorizado("Falta el token: inicia sesión")
    try:
        contenido = jwt.decode(token, configuracion.clave_secreta, algorithms=[ALGORITMO])
    except JWTError:
        raise no_autorizado("Token inválido o vencido")

    bibliotecario = sesion.query(Bibliotecario).filter_by(correo = contenido.get("sub")).first()

    if bibliotecario is None:
        raise no_autorizado("Token inválido o vencido")

    return bibliotecario
