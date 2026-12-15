from .conexion import base_datos
from ..modelos.auditoria import AuditoriaAdmin
from ..modelos.cliente import Cliente
from ..modelos.habito import CumplimientoHabito, Habito

_TABLAS = (Cliente, Habito, CumplimientoHabito, AuditoriaAdmin)


def inicializar_base_datos() -> None:
    """Crea las tablas necesarias si no existen (MySQL o SQLite local)."""
    db = base_datos()
    db.create_tables(_TABLAS, safe=True)
