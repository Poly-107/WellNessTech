from ..auxiliares import error_generico
from ..modelos.auditoria import AuditoriaAdmin


def guardar_auditoria(registro: AuditoriaAdmin):
    try:
        registro.save()
        return 1
    except Exception as error:
        print(f"{error_generico} no se pudo guardar la auditoría ({type(error).__name__}).")
        return None


def listado_auditoria(limite: int = 100):
    try:
        consulta = AuditoriaAdmin.select().order_by(AuditoriaAdmin.fecha_hora.desc())
        if limite and limite > 0:
            consulta = consulta.limit(int(limite))
        return list(consulta)
    except Exception as error:
        print(f"{error_generico} no se pudo consultar la auditoría ({type(error).__name__}).")
        return []
