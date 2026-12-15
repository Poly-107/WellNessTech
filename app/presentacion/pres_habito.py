from datetime import date

from prettytable import PrettyTable

from ..auxiliares import error_generico
from ..negocio import (
    cambiar_estado_habito,
    crear_habito,
    eliminar_habito,
    listar_habitos,
    obtener_habito,
    obtener_resumen_habito,
    obtener_resumen_semanal_cliente,
    obtener_vista_hoy,
    quitar_cumplimiento,
    registrar_cumplimiento,
)


def _cliente_actual(cliente):
    if cliente is None:
        print("Debe iniciar sesión para continuar.")
        return None
    return cliente


def _pedir_habito(cliente):
    habitos = listar_habitos(cliente)
    if not habitos:
        print("No tiene hábitos registrados. Cree uno primero.")
        return None

    tabla = PrettyTable()
    tabla.field_names = ["ID", "Nombre", "Categoría", "Frecuencia", "Meta", "Estado"]
    for habito in habitos:
        tabla.add_row(
            [
                habito.id_habito,
                habito.nombre,
                habito.categoria,
                habito.frecuencia,
                habito.meta,
                habito.estado,
            ]
        )
    print(tabla)

    entrada = input("Ingrese ID del hábito: ").strip()
    try:
        id_habito = int(entrada)
    except ValueError:
        print("ID inválido.")
        return None

    habito = obtener_habito(id_habito)
    propietario = getattr(habito, "cliente_habito", None) if habito is not None else None
    if habito is None or propietario != cliente.id_cliente:
        print("Hábito no encontrado.")
        return None
    return habito


def crear_habito_ui(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    print("\n=== CREAR HÁBITO ===")
    try:
        nombre = input("Nombre del hábito: ")
        categoria = input("Categoría (salud/estudio/productividad/bienestar): ")
        frecuencia = input("Frecuencia (diaria/dias_especificos/semanal): ")
        dias = ""
        if frecuencia.strip().lower() == "dias_especificos":
            dias = input("Días específicos (ej: lun,mie,vie): ")
        meta = input("Meta (número positivo): ")
        unidad = input("Unidad (ej: minutos, vasos) [opcional]: ")
        descripcion = input("Descripción [opcional]: ")

        crear_habito(
            cliente,
            nombre,
            categoria,
            frecuencia,
            meta,
            unidad=unidad,
            dias_especificos=dias,
            descripcion=descripcion,
        )
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
    except Exception as error:
        print(f"{error_generico} no se pudo crear el hábito ({type(error).__name__}).")


def panel_habitos(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    print("\n=== ADMINISTRAR HÁBITOS ===")
    try:
        habitos = listar_habitos(cliente)
        if not habitos:
            print("No tiene hábitos registrados.")
            return

        tabla = PrettyTable()
        tabla.field_names = [
            "ID",
            "Nombre",
            "Categoría",
            "Frecuencia",
            "Días",
            "Meta",
            "Unidad",
            "Estado",
        ]
        for habito in habitos:
            resumen = obtener_resumen_habito(habito)
            tabla.add_row(
                [
                    habito.id_habito,
                    habito.nombre,
                    habito.categoria,
                    habito.frecuencia,
                    habito.dias_especificos or "-",
                    habito.meta,
                    habito.unidad or "-",
                    f"{habito.estado} (racha {resumen['racha_actual']})",
                ]
            )
        print(tabla)

        print("1. Cambiar estado (pausar/activar/archivar)")
        print("2. Eliminar hábito (baja lógica)")
        print("0. Volver")
        opcion = input("Opción: ").strip()
        if opcion == "0":
            return
        if opcion == "1":
            habito = _pedir_habito(cliente)
            if habito is None:
                return
            nuevo = input("Nuevo estado (activo/pausado/archivado/eliminado): ")
            cambiar_estado_habito(habito, nuevo)
        elif opcion == "2":
            habito = _pedir_habito(cliente)
            if habito is None:
                return
            confirmar = input("¿Confirma eliminar el hábito? (s/n): ").strip().lower()
            if confirmar == "s":
                eliminar_habito(habito)
            else:
                print("Operación cancelada.")
        else:
            print("Opción inválida.")
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
    except Exception as error:
        print(f"{error_generico} no se pudo listar los hábitos ({type(error).__name__}).")


def registrar_cumplimiento_ui(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    print("\n=== REGISTRAR CUMPLIMIENTO ===")
    try:
        habito = _pedir_habito(cliente)
        if habito is None:
            return

        opcion = input("Registrar para [1] Hoy / [2] Fecha retroactiva: ").strip()
        if opcion == "1":
            fecha = date.today()
        elif opcion == "2":
            entrada = input("Fecha (YYYY-MM-DD, dentro de últimos 7 días): ").strip()
            try:
                fecha = date.fromisoformat(entrada)
            except ValueError:
                print("Formato de fecha inválido. Use YYYY-MM-DD.")
                return
        else:
            print("Opción inválida.")
            return

        cantidad = input("Cantidad lograda (ENTER = 1): ").strip() or "1"
        observacion = input("Observación [opcional]: ")
        registrar_cumplimiento(habito, fecha, cantidad, observacion)
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
    except Exception as error:
        print(f"{error_generico} no se pudo registrar el cumplimiento ({type(error).__name__}).")


def vista_hoy(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    try:
        vista = obtener_vista_hoy(cliente)
        print(f"\n=== VISTA HOY ({vista['fecha']}) ===")
        if not vista["habitos"]:
            print("No tiene hábitos activos para hoy.")
            return

        tabla = PrettyTable()
        tabla.field_names = ["ID", "Hábito", "Categoría", "Meta", "Cumplido hoy"]
        for item in vista["habitos"]:
            tabla.add_row(
                [
                    item["id"],
                    item["nombre"],
                    item["categoria"],
                    f"{item['meta']} {item['unidad']}".strip(),
                    "Sí" if item["cumplido"] else "No",
                ]
            )
        print(tabla)
        print(
            f"Avance diario: {vista['completados']}/{vista['total_programados']} "
            f"({vista['porcentaje']}%)"
        )
    except Exception as error:
        print(f"{error_generico} no se pudo calcular la vista de hoy ({type(error).__name__}).")


def consultar_rachas_y_logros(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    try:
        habitos = listar_habitos(cliente)
        if not habitos:
            print("No tiene hábitos registrados.")
            return

        tabla = PrettyTable()
        tabla.field_names = ["ID", "Hábito", "Racha actual", "Mejor racha", "Logros"]
        for habito in habitos:
            resumen = obtener_resumen_habito(habito)
            logros = ", ".join(f"{h} días" for h in resumen["logros"]) or "-"
            tabla.add_row(
                [
                    habito.id_habito,
                    habito.nombre,
                    resumen["racha_actual"],
                    resumen["mejor_racha"],
                    logros,
                ]
            )
        print(tabla)

        for habito in habitos:
            resumen = obtener_resumen_habito(habito)
            print(f"{habito.nombre}: {resumen['mensaje']}")
    except Exception as error:
        print(f"{error_generico} no se pudieron calcular las rachas ({type(error).__name__}).")


def resumen_semanal_ui(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    try:
        resumen = obtener_resumen_semanal_cliente(cliente)
        print(f"\n=== RESUMEN SEMANAL ({resumen['periodo']}) ===")
        if not resumen["estadisticas"]:
            print("No hay datos suficientes para generar el resumen.")
            return

        tabla = PrettyTable()
        tabla.field_names = ["Hábito", "Cumplimiento semanal"]
        for item in resumen["estadisticas"]:
            tabla.add_row([item["nombre"], f"{item['porcentaje']}%"])
        print(tabla)

        logros = resumen["resumen"]["logros"]
        print(f"Logros: {', '.join(logros) if logros else 'ninguno'}")

        menor = resumen["resumen"]["habito_menor_cumplimiento"]
        print(f"Hábito de menor cumplimiento: {menor}")
        print(f"Sugerencia: {resumen['resumen']['sugerencia']}")
    except Exception as error:
        print(f"{error_generico} no se pudo generar el resumen ({type(error).__name__}).")


def quitar_cumplimiento_ui(cliente):
    cliente = _cliente_actual(cliente)
    if cliente is None:
        return
    print("\n=== QUITAR CUMPLIMIENTO ===")
    try:
        habito = _pedir_habito(cliente)
        if habito is None:
            return
        entrada = input("Fecha del cumplimiento (YYYY-MM-DD): ").strip()
        quitar_cumplimiento(habito, entrada)
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
    except Exception as error:
        print(f"{error_generico} no se pudo quitar el cumplimiento ({type(error).__name__}).")
