import hashlib
import hmac
import secrets
from datetime import date, datetime

from prettytable import PrettyTable

from ..auxiliares import (
    validar_contrasena,
    validar_correo,
    validar_fecha_nacimiento,
    validar_rut,
)
from ..datos.repo_cliente import (
    cliente_por_correo,
    cliente_por_rut,
    guardar_cliente,
    listado_clientes,
    listado_clientes_habilitados,
)
from ..modelos.cliente import Cliente
from . import seguridad_acceso
from .nego_auditoria import registrar_auditoria

_ITERACIONES = 120_000


def hash_contrasena(contrasena: str) -> str:
    """Genera un hash PBKDF2 con sal aleatoria (nunca guarda la clave)."""
    sal = secrets.token_hex(16)
    derivada = hashlib.pbkdf2_hmac(
        "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal), _ITERACIONES
    )
    return f"pbkdf2_sha256${_ITERACIONES}${sal}${derivada.hex()}"


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    if not contrasena or not hash_guardado:
        return False
    try:
        algoritmo, iteraciones, sal, derivada = hash_guardado.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        calculada = hashlib.pbkdf2_hmac(
            "sha256",
            contrasena.encode("utf-8"),
            bytes.fromhex(sal),
            int(iteraciones),
        )
        return hmac.compare_digest(calculada.hex(), derivada)
    except (ValueError, TypeError):
        return False


def cargar_clientes(tabla: PrettyTable):
    clientes = listado_clientes_habilitados()
    tabla.field_names = [
        "Id",
        "RUT",
        "Nombre Completo",
        "Correo",
        "Fecha Nacimiento",
        "Fecha Incorporación",
    ]

    for cliente in clientes:
        tabla.add_row(
            [
                cliente.id_cliente,
                cliente.rut_cliente,
                f"{cliente.nombre_cliente} {cliente.apellido_cliente}",
                cliente.correo_cliente,
                cliente.fecha_nacimiento_cliente,
                cliente.fecha_incorporacion_cliente,
            ]
        )

    return tabla


def cargar_cliente(tabla: PrettyTable, rut):
    tabla.field_names = [
        "Id",
        "RUT",
        "Nombre Completo",
        "Correo",
        "Fecha Nacimiento",
        "Fecha Incorporación",
        "Estado",
    ]
    cliente = cliente_por_rut(rut)

    if cliente:
        habilitado = "Habilitado" if cliente.cliente_habilitado else "Deshabilitado"
        tabla.add_row(
            [
                cliente.id_cliente,
                cliente.rut_cliente,
                f"{cliente.nombre_cliente} {cliente.apellido_cliente}",
                cliente.correo_cliente,
                cliente.fecha_nacimiento_cliente,
                cliente.fecha_incorporacion_cliente,
                habilitado,
            ]
        )

    return tabla, cliente


def crear_cliente(
    str_rut, str_nombre, str_apellido, str_correo, str_fecha_nacimiento, contrasena=None
):
    rut_valido, mensaje = validar_rut(str_rut)
    if not rut_valido:
        print(f"No se pudo crear el cliente: {mensaje}")
        return None

    correo_valido, mensaje_correo = validar_correo(str_correo)
    if not correo_valido:
        print(f"No se pudo crear el cliente: {mensaje_correo}")
        return None

    if cliente_por_rut(rut_valido):
        print("Ya existe un cliente registrado con ese RUT.")
        return None
    if cliente_por_correo(correo_valido):
        print("Ya existe un cliente registrado con ese correo.")
        return None

    if contrasena is not None:
        clave_valida, mensaje_clave = validar_contrasena(contrasena)
        if not clave_valida:
            print(f"No se pudo crear el cliente: {mensaje_clave}")
            return None

    nuevo_cliente = Cliente()
    nuevo_cliente.rut_cliente = rut_valido
    nuevo_cliente.nombre_cliente = str_nombre.strip().title()
    nuevo_cliente.apellido_cliente = str_apellido.strip().title()
    nuevo_cliente.correo_cliente = correo_valido
    fecha_valida, mensaje_fecha = validar_fecha_nacimiento(str_fecha_nacimiento)
    if not fecha_valida:
        print(f"No se pudo crear el cliente: {mensaje_fecha}")
        return None
    nuevo_cliente.fecha_nacimiento_cliente = datetime.strptime(fecha_valida, "%d/%m/%Y").date()
    nuevo_cliente.fecha_incorporacion_cliente = datetime.now()
    nuevo_cliente.cliente_habilitado = True
    if contrasena is not None:
        nuevo_cliente.contrasena_hash = hash_contrasena(contrasena)

    respuesta = guardar_cliente(nuevo_cliente)
    if respuesta == 1:
        print(
            f"Cliente {nuevo_cliente.apellido_cliente}, "
            f"{nuevo_cliente.nombre_cliente} guardado con éxito."
        )
        return nuevo_cliente
    return None


def modificar_cliente(
    cliente: Cliente, str_rut, str_nombre, str_apellido, str_correo, str_fecha_nacimiento
):
    if cliente is None:
        print("Cliente no encontrado.")
        return None

    if str_rut and str_rut != cliente.rut_cliente:
        rut_valido, mensaje = validar_rut(str_rut)
        if not rut_valido:
            print(f"No se pudo modificar el cliente: {mensaje}")
            return None
        cliente.rut_cliente = rut_valido

    if str_nombre and str_nombre.strip():
        cliente.nombre_cliente = str_nombre.strip().title()
    if str_apellido and str_apellido.strip():
        cliente.apellido_cliente = str_apellido.strip().title()

    if str_correo and str_correo != cliente.correo_cliente:
        correo_valido, mensaje = validar_correo(str_correo)
        if not correo_valido:
            print(f"No se pudo modificar el cliente: {mensaje}")
            return None
        cliente.correo_cliente = correo_valido

    if str_fecha_nacimiento:
        fecha_valida, mensaje = validar_fecha_nacimiento(str_fecha_nacimiento)
        if not fecha_valida:
            print(f"No se pudo modificar el cliente: {mensaje}")
            return None
        cliente.fecha_nacimiento_cliente = datetime.strptime(
            fecha_valida, "%d/%m/%Y"
        ).date()

    respuesta = guardar_cliente(cliente)
    if respuesta == 1:
        print(
            f"Cliente {cliente.apellido_cliente}, "
            f"{cliente.nombre_cliente} modificado con éxito."
        )
        return cliente
    return None


def autenticar_cliente(rut, contrasena):
    """Valida credenciales con tiempo constante; retorna Cliente o None.

    Bloquea temporalmente el acceso tras 5 intentos fallidos consecutivos
    (OWASP A07). El bloqueo se mantiene por identificador normalizado.
    """
    rut_valido, _ = validar_rut(rut)
    identificador = rut_valido or str(rut or "")

    bloqueado, _, _ = seguridad_acceso.esta_bloqueado(identificador)
    if bloqueado:
        return None

    if not rut_valido:
        seguridad_acceso.registrar_intento_fallido(identificador)
        return None

    cliente = cliente_por_rut(rut_valido)
    if cliente is None or not cliente.cliente_habilitado:
        seguridad_acceso.registrar_intento_fallido(identificador)
        return None
    if not verificar_contrasena(contrasena, cliente.contrasena_hash):
        seguridad_acceso.registrar_intento_fallido(identificador)
        return None

    seguridad_acceso.registrar_intento_exitoso(identificador)
    return cliente


def obtener_mensaje_bloqueo(rut) -> str:
    """Devuelve el mensaje controlado de bloqueo ('' si no está bloqueado).

    Pensado para consumo desde consola y GUI sin exponer detalles técnicos.
    """
    bloqueado, _, mensaje = seguridad_acceso.esta_bloqueado(rut)
    return mensaje if bloqueado else ""


def listar_usuarios_admin(administrador):
    """Lista todas las cuentas (solo Administrador) y audita la consulta."""
    _exigir_administrador(administrador)
    usuarios = listado_clientes()
    registrar_auditoria(
        administrador.rut_cliente,
        "CONSULTA_PANEL_ADMIN",
        f"Consulta de usuarios: {len(usuarios)} cuentas listadas.",
        exitoso=True,
    )
    return usuarios


def cambiar_estado_cuenta(administrador, rut_objetivo: str, habilitado: bool):
    """Habilita o deshabilita una cuenta (solo Administrador) con auditoría."""
    _exigir_administrador(administrador)

    rut_valido, mensaje = validar_rut(rut_objetivo)
    if not rut_valido:
        registrar_auditoria(
            administrador.rut_cliente,
            "CAMBIO_ESTADO_CUENTA",
            f"RUT objetivo inválido: {str(rut_objetivo)[:20]}",
            exitoso=False,
        )
        print(f"No se pudo cambiar el estado de la cuenta: {mensaje}")
        return None

    objetivo = cliente_por_rut(rut_valido)
    if objetivo is None:
        registrar_auditoria(
            administrador.rut_cliente,
            "CAMBIO_ESTADO_CUENTA",
            f"Cuenta no encontrada: {rut_valido}",
            exitoso=False,
        )
        print("Cliente no encontrado.")
        return None

    nuevo_estado = bool(habilitado)
    if bool(objetivo.cliente_habilitado) == nuevo_estado:
        estado = "habilitada" if nuevo_estado else "deshabilitada"
        print(f"La cuenta ya estaba {estado}.")
        return objetivo

    objetivo.cliente_habilitado = nuevo_estado
    respuesta = guardar_cliente(objetivo)
    estado_txt = "habilitada" if nuevo_estado else "deshabilitada"
    registrar_auditoria(
        administrador.rut_cliente,
        "CAMBIO_ESTADO_CUENTA",
        f"Cuenta {rut_valido} {estado_txt}.",
        exitoso=respuesta == 1,
    )
    if respuesta == 1:
        print(f"Cuenta {rut_valido} {estado_txt} con éxito.")
        return objetivo
    print("No se pudo actualizar el estado de la cuenta.")
    return None


def _exigir_administrador(administrador) -> None:
    if administrador is None or not es_administrador(administrador.rut_cliente):
        if administrador is not None:
            registrar_auditoria(
                administrador.rut_cliente,
                "ACCESO_DENEGADO",
                "Intento de acción administrativa sin permisos.",
                exitoso=False,
            )
        raise PermissionError("Se requiere rol Administrador.")


def es_administrador(rut: str) -> bool:
    """Rol Administrador: primer RUT configurado en WELLNESSTECH_ADMIN_RUT."""
    from decouple import config

    admin_rut = config("WELLNESSTECH_ADMIN_RUT", default="").strip()
    if not admin_rut or not rut:
        return False
    rut_admin_valido, _ = validar_rut(admin_rut)
    return bool(rut_admin_valido) and rut_admin_valido == rut.strip()


def existe_algun_cliente() -> bool:
    """Indica si ya hay al menos un cliente habilitado registrado."""
    return len(listado_clientes_habilitados()) > 0
