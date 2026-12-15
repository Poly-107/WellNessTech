from ..auxiliares import error_generico
from ..modelos.cliente import Cliente


def listado_clientes_habilitados():
    return list(Cliente.select().where(Cliente.cliente_habilitado == True).order_by(Cliente.id_cliente))


def listado_clientes_deshabilitados():
    return list(Cliente.select().where(Cliente.cliente_habilitado == False).order_by(Cliente.id_cliente))


def listado_clientes():
    return list(Cliente.select().order_by(Cliente.id_cliente))


def guardar_cliente(cliente: Cliente):
    try:
        cliente.save()
        return 1
    except Exception as error:
        print(f"{error_generico} no se pudo guardar el cliente.")
        print(f"Detalle: {type(error).__name__}")
        return None


def cliente_por_rut(rut):
    if not isinstance(rut, str) or not rut.strip():
        return None
    try:
        return Cliente.select().where(Cliente.rut_cliente == rut.strip()).first()
    except Exception as error:
        print(f"{error_generico} no se pudo consultar el cliente ({type(error).__name__}).")
        return None


def cliente_por_id(id_cliente):
    if isinstance(id_cliente, bool) or not isinstance(id_cliente, int) or id_cliente <= 0:
        return None
    try:
        return Cliente.get_or_none(Cliente.id_cliente == id_cliente)
    except Exception as error:
        print(f"{error_generico} no se pudo consultar el cliente ({type(error).__name__}).")
        return None


def cliente_por_correo(correo):
    if not isinstance(correo, str) or not correo.strip():
        return None
    try:
        return (
            Cliente.select()
            .where(Cliente.correo_cliente == correo.strip().lower())
            .first()
        )
    except Exception as error:
        print(f"{error_generico} no se pudo consultar el cliente ({type(error).__name__}).")
        return None
