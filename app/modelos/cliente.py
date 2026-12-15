from peewee import SQL, AutoField, BooleanField, DateField, CharField, DateTimeField

from datetime import datetime

from .base import BaseModel

        
class Cliente(BaseModel):
    id_cliente = AutoField()
    rut_cliente = CharField(max_length=12,null=False,unique=True)
    nombre_cliente = CharField(max_length=25,null=False)
    apellido_cliente = CharField(max_length=25,null=False)
    correo_cliente = CharField(max_length=255,null=False,unique=True)
    fecha_nacimiento_cliente = DateField(null=True)
    fecha_incorporacion_cliente = DateTimeField(null=False, default=datetime.now)
    cliente_habilitado = BooleanField(default=True, constraints=[SQL("DEFAULT 1")])
    contrasena_hash = CharField(max_length=255, null=True)

    class Meta:
        table_name = 'clientes'

    def __str__(self):
        return f"{self.apellido_cliente}, {self.nombre_cliente}"
