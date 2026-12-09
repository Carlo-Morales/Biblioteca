from app.excepciones import LibroNoEncontradoError
from app.modelos import Libro


class Catalogo:
            
    def __init__(self, sesion):
        self._sesion = sesion

    def agregar_libro(self, nombre, autor_id, editorial_id):
        libro = Libro(nombre=nombre, autor_id=autor_id, editorial_id=editorial_id)
        self._sesion.add(libro)
        self._sesion.commit()
        return libro

    def listar_libros(self):
        libros_list = []
        for libro in self._sesion.query(Libro).order_by(Libro.id).all():
            libros_list.append(libro.mostrar())
        return libros_list

    def buscar(self, libro_id):
        libro = self._sesion.get(Libro, libro_id)
        if libro is None:
            raise LibroNoEncontradoError(f"No existe un libro con id {libro_id}")
        return libro

    def total_libros(self):
        return self._sesion.query(Libro).count()
