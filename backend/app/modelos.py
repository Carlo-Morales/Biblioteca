from datetime import date

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.basedatos import Base


class Autor(Base):
    __tablename__ = "autores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)

    libros: Mapped[list["Libro"]] = relationship(
        back_populates="autor", order_by="Libro.id"
    )

    def __repr__(self):
        return f"<Autor {self.id}: {self.nombre}>"


class Editorial(Base):
    __tablename__ = "editoriales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)

    libros: Mapped[list["Libro"]] = relationship(
        back_populates="editorial", order_by="Libro.id"
    )

    def __repr__(self):
        return f"<Editorial {self.id}: {self.nombre}>"


class Libro(Base):
    __tablename__ = "libros"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    editorial_id: Mapped[int] = mapped_column(ForeignKey("editoriales.id"))

    autor: Mapped["Autor"] = relationship(back_populates="libros")
    editorial: Mapped["Editorial"] = relationship(back_populates="libros")

    # Lado opuesto de Prestamo.libro: back_populates necesita que existan ambos lados.
    prestamos: Mapped[list["Prestamo"]] = relationship(
        back_populates="libro", order_by="Prestamo.id"
    )

    def mostrar(self):
        return {
            "id" : self.id,
            
            "nombre" : self.nombre,
            
            "autor" : {
                "id" : self.autor.id,
                "nombre" : self.autor.nombre
            },
            
            "editorial" : {
                "nombre" : self.editorial.nombre
            }
        }


    def __repr__(self):
        return f"<Libro {self.id}: {self.nombre}>"

class Usuario(Base):
    __tablename__ = "usuarios"
    
    id : Mapped[int] = mapped_column(primary_key=True)
    nombre : Mapped[str] = mapped_column(String(100))
    edad : Mapped[int]
    direccion : Mapped[str] = mapped_column(String(200))
    
    prestamos: Mapped[list["Prestamo"]] = relationship(
        back_populates = "usuario", order_by = "Prestamo.id"
    )
    
    # Solo lectura: los préstamos se crean a través de Prestamo (que tiene fechas),
    # así que esta relación no debe escribir en la tabla "prestamos".
    libros : Mapped[list["Libro"]] = relationship(
        secondary = "prestamos", viewonly = True
    )

    def __repr__(self):
        return f"<Usuario {self.id}: {self.nombre}>"

class Prestamo(Base):
    
    __tablename__ = "prestamos"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id:Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    libro_id: Mapped[int] = mapped_column(ForeignKey("libros.id"))
    fecha_inicio: Mapped[date] = mapped_column(default = date.today)
    fecha_entrega: Mapped[date]
    
    usuario: Mapped["Usuario"] = relationship(back_populates="prestamos")
    libro: Mapped["Libro"] = relationship (back_populates="prestamos")
    
    def __repr__(self):
        return f"<Préstamo usuario = {self.usuario_id} libro = {self.libro_id}>"

class Bibliotecario(Base):
    __tablename__ = "bibliotecarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    turno: Mapped[str] = mapped_column(String(20))
    correo: Mapped[str] = mapped_column(String(120), unique=True)
    contrasena_hash: Mapped[str] = mapped_column(String(80))

    def __repr__(self):
        return f"<Bibliotecario {self.id}: {self.correo}>"