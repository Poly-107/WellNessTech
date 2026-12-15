import os
from pathlib import Path

from decouple import config
from peewee import DatabaseProxy, MySQLDatabase, SqliteDatabase

_MODO_LOCAL = config("WELLNESSTECH_MODO_LOCAL", default="auto", cast=str)
_RUTA_LOCAL = config("WELLNESSTECH_DB_LOCAL", default="", cast=str)


def _ruta_base_local() -> str:
    if _RUTA_LOCAL:
        return _RUTA_LOCAL
    raiz = Path(__file__).resolve().parent.parent.parent
    return str(raiz / "wellnesstech_local.db")


def _crear_conexion_mysql() -> MySQLDatabase:
    # variable, la conexión simplemente falla y se usa SQLite local.
    return MySQLDatabase(
        config("db", default="wellnesstech_db"),
        charset="utf8mb4",
        host=config("host", default="localhost"),
        port=config("port", default=3306, cast=int),
        user=config("user", default="wellnesstech_user"),
        password=config("password", default=""),
        connect_timeout=3,
    )


def _crear_conexion_local() -> SqliteDatabase:
    return SqliteDatabase(_ruta_base_local(), pragmas={"foreign_keys": 1})


class _ConexionResiliente(DatabaseProxy):
    """Usa MySQL si está disponible; si no, cae a una base local SQLite."""

    def _inicializar(self) -> None:
        if self.obj is not None:
            return

        if _MODO_LOCAL.strip().lower() in ("1", "true", "si", "local"):
            self.initialize(_crear_conexion_local())
            return

        try:
            conexion = _crear_conexion_mysql()
            conexion.connect()
            conexion.close()
            self.initialize(conexion)
            return
        except Exception:
            if _MODO_LOCAL.strip().lower() == "mysql":
                raise
            self.initialize(_crear_conexion_local())

    def __getattr__(self, nombre):
        self._inicializar()
        return super().__getattr__(nombre)


database = _ConexionResiliente()


def base_datos():
    database._inicializar()
    return database


def es_modo_local() -> bool:
    db = base_datos()
    return isinstance(getattr(db, "obj", None), SqliteDatabase)
