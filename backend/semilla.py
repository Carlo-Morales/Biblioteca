from sqlalchemy.orm import Session

from app.basedatos import Sesion
from app.catalogo import Catalogo
from app.config import configuracion
from app.modelos import Autor, Bibliotecario, Editorial, Libro
from app.seguridad import hashear


def base_vacia(sesion: Session) -> bool:
    # Solo se siembra una base sin catálogo ni cuentas: así correr la semilla
    # dos veces no choca con los nombres y correos únicos.
    modelos = (Autor, Editorial, Libro, Bibliotecario)
    return all(sesion.query(modelo).first() is None for modelo in modelos)


def sembrar(sesion: Session, correo: str, contrasena: str) -> None:
    rulfo = Autor(nombre="Juan Rulfo")
    garro = Autor(nombre="Elena Garro")
    fce = Editorial(nombre="Fondo de Cultura Económica")
    mortiz = Editorial(nombre="Joaquín Mortiz")
    sesion.add_all([rulfo, garro, fce, mortiz])
    sesion.commit()

    catalogo = Catalogo(sesion)
    catalogo.agregar_libro("Pedro Páramo", rulfo.id, fce.id)
    catalogo.agregar_libro("El llano en llamas", rulfo.id, fce.id)
    catalogo.agregar_libro("Los recuerdos del porvenir", garro.id, mortiz.id)

    # En la base solo se guarda el hash: ni quien lea la tabla ve la contraseña.
    ximena = Bibliotecario(
        nombre="Ximena Ruvalcaba",
        turno="matutino",
        correo=correo,
        contrasena_hash=hashear(contrasena),
    )
    sesion.add(ximena)
    sesion.commit()


def sembrar_si_esta_vacia(sesion: Session) -> bool:
    """Siembra con los datos del .env si la base está vacía. Dice si sembró."""
    if not base_vacia(sesion):
        return False
    sembrar(
        sesion,
        configuracion.correo_bibliotecaria,
        configuracion.contrasena_bibliotecaria,
    )
    return True


if __name__ == "__main__":
    with Sesion() as sesion:
        if sembrar_si_esta_vacia(sesion):
            print("Libros en el catálogo:", Catalogo(sesion).total_libros())
            print("Bibliotecaria sembrada:", configuracion.correo_bibliotecaria)
        else:
            print("La base ya tiene datos: no se sembró nada.")
