from importlib import import_module

from .conexion import base_datos, database, es_modo_local

_REPOSITORIOS = {
    "cliente_por_id": "repo_cliente",
    "cliente_por_rut": "repo_cliente",
    "cliente_por_correo": "repo_cliente",
    "guardar_cliente": "repo_cliente",
    "listado_clientes": "repo_cliente",
    "listado_clientes_deshabilitados": "repo_cliente",
    "listado_clientes_habilitados": "repo_cliente",
    "guardar_habito": "repo_habito",
    "habito_por_id": "repo_habito",
    "habito_por_nombre": "repo_habito",
    "eliminar_habito": "repo_habito",
    "listado_habitos": "repo_habito",
    "guardar_cumplimiento": "repo_habito",
    "listado_cumplimientos": "repo_habito",
    "eliminar_cumplimiento": "repo_habito",
}

__all__ = ["base_datos", "database", "es_modo_local", *_REPOSITORIOS]


def __getattr__(nombre):
    modulo = _REPOSITORIOS.get(nombre)
    if modulo is None:
        raise AttributeError(f"module {__name__!r} has no attribute {nombre!r}")
    return getattr(import_module(f".{modulo}", __name__), nombre)
