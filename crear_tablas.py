import modelos  # noqa: F401  Registra las clases en Base.metadata (si no, no se crea ninguna tabla).
from basedatos import Base, crear_base_si_no_existe, motor

# Script de desarrollo: deja la base como recién nacida. Borra lo que haya.
crear_base_si_no_existe()
Base.metadata.drop_all(motor)
Base.metadata.create_all(motor)
print("Tablas registradas:", sorted(Base.metadata.tables))
