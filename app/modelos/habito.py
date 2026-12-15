from peewee import (
    AutoField,
    BooleanField,
    CharField,
    DateField,
    DateTimeField,
    DecimalField,
    ForeignKeyField,
    TextField,
)

from datetime import date, datetime

from .base import BaseModel
from .cliente import Cliente


class Habito(BaseModel):
    id_habito = AutoField()
    cliente = ForeignKeyField(
        Cliente,
        backref="habitos",
        column_name="cliente_habito",
        on_delete="CASCADE",
    )
    nombre = CharField(max_length=100, null=False)
    descripcion = TextField(null=True)
    categoria = CharField(max_length=20, null=False)
    frecuencia = CharField(max_length=20, null=False)
    dias_especificos = CharField(max_length=20, null=True)
    meta = DecimalField(max_digits=10, decimal_places=2, null=False)
    unidad = CharField(max_length=30, null=True)
    fecha_inicio = DateField(default=date.today)
    estado = CharField(max_length=15, default="activo")
    habito_habilitado = BooleanField(default=True)
    fecha_incorporacion = DateTimeField(default=datetime.now)

    class Meta:
        table_name = "habitos"

    def __str__(self) -> str:
        return f"{self.nombre} ({self.categoria})"


class CumplimientoHabito(BaseModel):
    id_cumplimiento = AutoField()
    habito = ForeignKeyField(
        Habito,
        backref="cumplimientos",
        column_name="habito_cumplimiento",
        on_delete="CASCADE",
    )
    fecha_cumplimiento = DateField(null=False)
    cantidad = DecimalField(max_digits=10, decimal_places=2, default=1)
    observacion = CharField(max_length=255, null=True)
    fecha_registro = DateTimeField(default=datetime.now)

    class Meta:
        table_name = "cumplimientos_habito"
        indexes = ((("habito", "fecha_cumplimiento"), True),)

    def __str__(self) -> str:
        return f"{self.habito.nombre} - {self.fecha_cumplimiento}"
