from datetime import datetime

from peewee import AutoField, BooleanField, CharField, DateTimeField, TextField

from .base import BaseModel


class AuditoriaAdmin(BaseModel):
    """Registro de acciones administrativas (OWASP A09 - Logging).

    Nunca almacena contraseñas, hashes ni datos sensibles: solo RUT del
    administrador, acción, detalle resumido y resultado.
    """

    id_auditoria = AutoField()
    fecha_hora = DateTimeField(default=datetime.now, null=False)
    rut_administrador = CharField(max_length=12, null=False)
    accion = CharField(max_length=60, null=False)
    detalle = TextField(null=True)
    exitoso = BooleanField(default=True)

    class Meta:
        table_name = "auditoria_admin"
        indexes = ((("rut_administrador", "fecha_hora"), False),)

    def __str__(self) -> str:
        return f"{self.fecha_hora} | {self.rut_administrador} | {self.accion}"
