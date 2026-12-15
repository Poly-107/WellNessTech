from peewee import Model

from ..datos.conexion import database


class BaseModel(Model):
    class Meta:
        database = database
