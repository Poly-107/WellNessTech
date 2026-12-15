from getpass import getpass

from prettytable import PrettyTable

from ..auxiliares import (
    error_generico,
    sanitizar_texto,
    validar_contrasena,
    validar_correo,
    validar_fecha_nacimiento,
    validar_rut,
)
from ..negocio import (
    autenticar_cliente,
    cargar_cliente,
    cargar_clientes,
    crear_cliente,
    es_administrador,
    existe_algun_cliente,
    modificar_cliente,
    obtener_mensaje_bloqueo,
)


def listado_clientes():
    print("LISTADO CLIENTES")
    print("================\n")
    try:
        tabla_clientes = PrettyTable()
        tabla_clientes = cargar_clientes(tabla_clientes)
        print(tabla_clientes)
    except Exception as error:
        print(f"{error_generico} no se pudo obtener el listado ({type(error).__name__}).")


def ingresar_cliente():
    """Solicita datos por consola y registra una cuenta nueva.

    Retorna el Cliente creado o None si la operación se cancela o falla.
    """
    print("AGREGAR NUEVO CLIENTE")
    print("=====================")
    print("Ingrese Datos de Cliente\n")
    try:
        rut = ""
        while rut == "":
            entrada = input("RUT (12.345.678-5): ")
            rut, respuesta = validar_rut(entrada)
            print(respuesta)

        nombre = ""
        while nombre == "":
            entrada = input("Nombre: ")
            limpio, mensaje = sanitizar_texto(entrada, 25)
            if limpio:
                nombre = limpio
            else:
                print(mensaje)

        apellido = ""
        while apellido == "":
            entrada = input("Apellido: ")
            limpio, mensaje = sanitizar_texto(entrada, 25)
            if limpio:
                apellido = limpio
            else:
                print(mensaje)

        correo = ""
        while correo == "":
            entrada = input("Correo: ")
            correo, mensaje = validar_correo(entrada)
            print(mensaje)

        fecha_nacimiento = ""
        while fecha_nacimiento == "":
            entrada = input("Fecha Nacimiento (dd/mm/yyyy): ")
            fecha_nacimiento, mensaje = validar_fecha_nacimiento(entrada)
            print(mensaje)

        contrasena = ""
        while contrasena == "":
            entrada = getpass("Contraseña (mínimo 8 caracteres): ")
            contrasena, mensaje = validar_contrasena(entrada)
            print(mensaje)

        return crear_cliente(
            rut, nombre, apellido, correo, fecha_nacimiento, contrasena
        )
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
        return None
    except Exception as error:
        print(f"{error_generico} no se pudo registrar el cliente ({type(error).__name__}).")
        return None


def actualizar_cliente(cliente_actual=None):
    print("MODIFICAR CLIENTE")
    print("=================")
    try:
        if cliente_actual is None:
            rut = input("Ingrese RUT cliente a modificar: ")
        else:
            rut = cliente_actual.rut_cliente

        tabla_cliente = PrettyTable()
        tabla_cliente, cliente = cargar_cliente(tabla_cliente, rut)
        print(tabla_cliente)
        if cliente is None:
            print("Cliente no encontrado.")
            return

        if cliente_actual is not None and not es_administrador(cliente_actual.rut_cliente):
            if cliente.id_cliente != cliente_actual.id_cliente:
                print("No tiene permisos para modificar otro cliente.")
                return

        entrada = input("Nuevo RUT (ENTER para mantener): ")
        rut_nuevo = cliente.rut_cliente
        if entrada.strip():
            rut_validado, mensaje = validar_rut(entrada)
            print(mensaje)
            if rut_validado:
                rut_nuevo = rut_validado

        entrada = input("Nuevo Nombre (ENTER para mantener): ")
        nombre = cliente.nombre_cliente
        if entrada.strip():
            limpio, mensaje = sanitizar_texto(entrada, 25)
            if limpio:
                nombre = limpio
            else:
                print(mensaje)

        entrada = input("Nuevo Apellido (ENTER para mantener): ")
        apellido = cliente.apellido_cliente
        if entrada.strip():
            limpio, mensaje = sanitizar_texto(entrada, 25)
            if limpio:
                apellido = limpio
            else:
                print(mensaje)

        entrada = input("Nuevo Correo (ENTER para mantener): ")
        correo = cliente.correo_cliente
        if entrada.strip():
            correo_validado, mensaje = validar_correo(entrada)
            print(mensaje)
            if correo_validado:
                correo = correo_validado

        entrada = input("Nueva Fecha Nacimiento (dd/mm/yyyy) (ENTER para mantener): ")
        fecha_nacimiento = ""
        if entrada.strip():
            fecha_validada, mensaje = validar_fecha_nacimiento(entrada)
            print(mensaje)
            if fecha_validada:
                fecha_nacimiento = fecha_validada

        modificar_cliente(cliente, rut_nuevo, nombre, apellido, correo, fecha_nacimiento)
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
    except Exception as error:
        print(f"{error_generico} no se pudo modificar el cliente ({type(error).__name__}).")


def iniciar_sesion():
    """Solicita credenciales y retorna el Cliente autenticado (o None)."""
    print("\n=== INICIO DE SESIÓN WELLNESSTECH ===")
    try:
        if not existe_algun_cliente():
            print("Aún no hay cuentas registradas. Use la opción de registrarse.")
            return None

        rut = input("RUT: ")
        contrasena = getpass("Contraseña: ")
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
        return None
    except Exception as error:
        print(f"{error_generico} no se pudo verificar el acceso ({type(error).__name__}).")
        return None

    try:
        cliente = autenticar_cliente(rut, contrasena)
    except Exception as error:
        print(f"{error_generico} no se pudo verificar el acceso ({type(error).__name__}).")
        return None

    if cliente is None:
        bloqueo = obtener_mensaje_bloqueo(rut)
        if bloqueo:
            print(bloqueo)
        else:
            print("Credenciales inválidas o usuario deshabilitado. Intente nuevamente.")
        return None

    rol = "Administrador" if es_administrador(cliente.rut_cliente) else "Usuario"
    print(f"Bienvenido/a {cliente.nombre_cliente} ({rol}).")
    return cliente
