from ..auxiliares import error_generico
from ..datos.inicializar import inicializar_base_datos
from ..negocio import existe_algun_cliente
from .pres_cliente import (
    actualizar_cliente,
    ingresar_cliente,
    iniciar_sesion,
    listado_clientes,
)
from .pres_habito import (
    consultar_rachas_y_logros,
    crear_habito_ui,
    panel_habitos,
    quitar_cumplimiento_ui,
    registrar_cumplimiento_ui,
    resumen_semanal_ui,
    vista_hoy,
)


def _ejecutar_menu(titulo: str, acciones: dict, cliente) -> None:
    """Bucle reutilizable para submenús de la aplicación."""
    while True:
        print(f"\n{titulo}")
        for numero, (etiqueta, _) in acciones.items():
            print(f"{numero}. {etiqueta}")
        print("0. Volver al menú principal")

        try:
            opcion = input("Seleccione una opción: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nSaliendo del menú.")
            return

        if opcion == "0":
            return
        accion = acciones.get(opcion)
        if accion is None:
            print("Opción inválida.")
            continue

        try:
            accion[1](cliente)
        except (KeyboardInterrupt, EOFError):
            print("\nOperación cancelada.")
        except Exception as error:
            print(f"{error_generico} no se pudo completar la acción ({type(error).__name__}).")


def menu_acceso():
    """Menú de acceso inicial: iniciar sesión, registrarse o salir.

    Retorna el Cliente autenticado que inicia sesión, o None si se sale.
    """
    while True:
        print("\n=== WELLNESSTECH - ACCESO ===")
        print("1. Iniciar sesión")
        print("2. Registrarse (crear cuenta)")
        print("0. Salir")

        try:
            opcion = input("Seleccione una opción: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nSaliendo del sistema...")
            return None

        if opcion == "0":
            print("Saliendo del sistema...")
            return None

        if opcion == "1":
            try:
                if not existe_algun_cliente():
                    print(
                        "No hay cuentas registradas todavía. "
                        "Use la opción 2 para crear una cuenta."
                    )
                    continue
            except Exception as error:
                print(
                    f"{error_generico} no se pudo consultar los usuarios "
                    f"({type(error).__name__})."
                )
                continue

            cliente = iniciar_sesion()
            if cliente is not None:
                return cliente
            continue

        if opcion == "2":
            cliente = ingresar_cliente()
            if cliente is not None:
                print("Cuenta creada. Ahora puede iniciar sesión con sus credenciales.")
            continue

        print("Opción inválida.")


def iniciar_menu() -> None:
    print("\n=== WELLNESSTECH - SEGUIMIENTO DE HÁBITOS ===")
    try:
        inicializar_base_datos()
    except Exception as error:
        print(f"{error_generico} no se pudo inicializar la base de datos ({type(error).__name__}).")
        return

    cliente = menu_acceso()
    if cliente is None:
        return

    while True:
        print("\n=== WELLNESSTECH - MENÚ PRINCIPAL ===")
        print(f"Sesión: {cliente.nombre_cliente} {cliente.apellido_cliente}")
        print("1. Usuarios / Clientes")
        print("2. Hábitos")
        print("3. Seguimiento y resúmenes")
        print("0. Salir")

        try:
            opcion = input("Seleccione una opción: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nSaliendo del sistema...")
            return

        if opcion == "0":
            print("Saliendo del sistema...")
            return
        try:
            if opcion == "1":
                menu_usuarios(cliente)
            elif opcion == "2":
                menu_habitos(cliente)
            elif opcion == "3":
                menu_seguimiento(cliente)
            else:
                print("Opción inválida.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperación cancelada.")
        except Exception as error:
            print(f"{error_generico} no se pudo completar la acción ({type(error).__name__}).")


def menu_usuarios(cliente) -> None:
    acciones = {
        "1": ("Listar usuarios / clientes", lambda _c: listado_clientes()),
        "2": ("Registrar usuario / cliente", lambda _c: ingresar_cliente()),
        "3": ("Actualizar perfil / cliente", lambda c: actualizar_cliente(c)),
    }
    _ejecutar_menu("=== MENÚ DE USUARIOS / CLIENTES ===", acciones, cliente)


def menu_habitos(cliente) -> None:
    acciones = {
        "1": ("Crear hábito", crear_habito_ui),
        "2": ("Listar / administrar hábitos", panel_habitos),
        "3": ("Registrar cumplimiento (Hoy / retroactivo)", registrar_cumplimiento_ui),
        "4": ("Quitar cumplimiento de una fecha", quitar_cumplimiento_ui),
    }
    _ejecutar_menu("=== MENÚ DE HÁBITOS ===", acciones, cliente)


def menu_seguimiento(cliente) -> None:
    acciones = {
        "1": ("Ver vista 'Hoy' y avance diario", vista_hoy),
        "2": ("Consultar rachas y logros", consultar_rachas_y_logros),
        "3": ("Generar resumen semanal", resumen_semanal_ui),
    }
    _ejecutar_menu("=== MENÚ DE SEGUIMIENTO Y RESÚMENES ===", acciones, cliente)
