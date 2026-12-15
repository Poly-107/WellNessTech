from datetime import date

from ..auxiliares import error_generico
from ..modelos.cliente import Cliente
from ..modelos.habito import CumplimientoHabito, Habito

ESTADOS_ACTIVOS = ("activo", "pausado", "archivado")


def _error(accion: str, error: Exception) -> None:
    print(f"{error_generico} no se pudo {accion} ({type(error).__name__}).")


def listado_habitos(cliente: Cliente, incluir_eliminados: bool = False):
    consulta = Habito.select().where(Habito.cliente == cliente)
    if not incluir_eliminados:
        consulta = consulta.where(Habito.estado != "eliminado")
    try:
        return list(consulta.order_by(Habito.id_habito))
    except Exception as error:
        _error("listar hábitos", error)
        return []


def habito_por_id(id_habito):
    if isinstance(id_habito, bool) or not isinstance(id_habito, int) or id_habito <= 0:
        return None
    try:
        return Habito.get_or_none(Habito.id_habito == id_habito)
    except Exception as error:
        _error("consultar hábito", error)
        return None


def habito_por_nombre(cliente: Cliente, nombre: str):
    if not isinstance(nombre, str) or not nombre.strip():
        return None
    try:
        return (
            Habito.select()
            .where(
                (Habito.cliente == cliente)
                & (Habito.nombre == nombre.strip())
                & (Habito.estado != "eliminado")
            )
            .first()
        )
    except Exception as error:
        _error("consultar hábito", error)
        return None


def guardar_habito(habito: Habito):
    try:
        habito.save()
        return 1
    except Exception as error:
        _error("guardar hábito", error)
        return None


def eliminar_habito(habito: Habito):
    """Baja lógica: marca el hábito como eliminado sin borrar historial."""
    try:
        habito.estado = "eliminado"
        habito.habito_habilitado = False
        habito.save()
        return 1
    except Exception as error:
        _error("eliminar hábito", error)
        return None


def guardar_cumplimiento(habito: Habito, fecha_cumplimiento: date, cantidad=1, observacion=None):
    try:
        existente = (
            CumplimientoHabito.select()
            .where(
                (CumplimientoHabito.habito == habito)
                & (CumplimientoHabito.fecha_cumplimiento == fecha_cumplimiento)
            )
            .first()
        )
        if existente:
            existente.cantidad = cantidad
            existente.observacion = observacion
            existente.save()
            return existente
        return CumplimientoHabito.create(
            habito=habito,
            fecha_cumplimiento=fecha_cumplimiento,
            cantidad=cantidad,
            observacion=observacion,
        )
    except Exception as error:
        _error("registrar cumplimiento", error)
        return None


def listado_cumplimientos(habito: Habito, desde: date = None, hasta: date = None):
    consulta = CumplimientoHabito.select().where(CumplimientoHabito.habito == habito)
    if desde is not None:
        consulta = consulta.where(CumplimientoHabito.fecha_cumplimiento >= desde)
    if hasta is not None:
        consulta = consulta.where(CumplimientoHabito.fecha_cumplimiento <= hasta)
    try:
        return list(consulta.order_by(CumplimientoHabito.fecha_cumplimiento))
    except Exception as error:
        _error("consultar cumplimientos", error)
        return []


def eliminar_cumplimiento(habito: Habito, fecha_cumplimiento: date):
    try:
        filas = (
            CumplimientoHabito.delete()
            .where(
                (CumplimientoHabito.habito == habito)
                & (CumplimientoHabito.fecha_cumplimiento == fecha_cumplimiento)
            )
            .execute()
        )
        return filas
    except Exception as error:
        _error("eliminar cumplimiento", error)
        return 0
