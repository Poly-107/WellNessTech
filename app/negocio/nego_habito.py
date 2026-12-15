from datetime import date, timedelta

HITOS_RACHA = (7, 30, 100)
VENTANA_RETROACTIVA_DIAS = 7
ESTADOS_HABITO = ("activo", "pausado", "archivado", "eliminado")
TRANSICIONES_PERMITIDAS = {
    "activo": {"pausado", "archivado", "eliminado"},
    "pausado": {"activo", "archivado", "eliminado"},
    "archivado": {"activo", "eliminado"},
    "eliminado": set(),
}


def _normalizar_fechas(fechas_cumplimiento) -> list[date]:
    if not fechas_cumplimiento:
        return []

    fechas_limpias: set[date] = set()
    for item in fechas_cumplimiento:
        if isinstance(item, date):
            fechas_limpias.add(item)
        elif isinstance(item, str):
            fechas_limpias.add(date.fromisoformat(item.strip()))
        else:
            raise TypeError(
                "Cada fecha debe ser un objeto date o un string ISO."
            )

    return sorted(fechas_limpias)


def calcular_rachas(fechas_cumplimiento, fecha_referencia=None) -> dict:
    """Calcula racha_actual y mejor_racha a partir de fechas cumplidas."""
    fechas = _normalizar_fechas(fechas_cumplimiento)
    if not fechas:
        return {"racha_actual": 0, "mejor_racha": 0}

    if fecha_referencia is None:
        ref = date.today()
    elif isinstance(fecha_referencia, date):
        ref = fecha_referencia
    elif isinstance(fecha_referencia, str):
        ref = date.fromisoformat(fecha_referencia.strip())
    else:
        raise TypeError("fecha_referencia debe ser date, str ISO o None.")

    mejor_racha = 1
    racha_temp = 1
    for i in range(1, len(fechas)):
        if fechas[i] - fechas[i - 1] == timedelta(days=1):
            racha_temp += 1
            if racha_temp > mejor_racha:
                mejor_racha = racha_temp
        else:
            racha_temp = 1

    set_fechas = set(fechas)
    if ref in set_fechas:
        inicio_racha = ref
    elif (ref - timedelta(days=1)) in set_fechas:
        inicio_racha = ref - timedelta(days=1)
    else:
        return {"racha_actual": 0, "mejor_racha": mejor_racha}

    racha_actual = 0
    cursor = inicio_racha
    while cursor in set_fechas:
        racha_actual += 1
        cursor -= timedelta(days=1)

    return {"racha_actual": racha_actual, "mejor_racha": mejor_racha}


def calcular_avance_diario(completados: int, total_programados: int) -> float:
    """Calcula el porcentaje de avance diario (0.0 a 100.0)."""
    if total_programados <= 0 or completados <= 0:
        return 0.0
    porcentaje = (completados / total_programados) * 100
    return round(min(porcentaje, 100.0), 2)


def calcular_porcentaje_cumplimiento(cumplidos: int, esperados: int) -> float:
    """Calcula el porcentaje de cumplimiento para un período o categoría."""
    if esperados <= 0 or cumplidos <= 0:
        return 0.0
    porcentaje = (cumplidos / esperados) * 100
    return round(min(porcentaje, 100.0), 2)


def obtener_logros_racha(racha_dias: int) -> list[int]:
    """Retorna los hitos de racha desbloqueados (7, 30, 100 días)."""
    if racha_dias < 0:
        raise ValueError("racha_dias no puede ser negativa.")
    return [hito for hito in HITOS_RACHA if racha_dias >= hito]


def es_fecha_retroactiva_valida(
    fecha_cumplimiento, fecha_referencia=None
) -> tuple[bool, str]:
    """Valida que la fecha esté dentro de los últimos 7 días."""
    if isinstance(fecha_cumplimiento, date):
        fecha_obj = fecha_cumplimiento
    elif isinstance(fecha_cumplimiento, str):
        try:
            fecha_obj = date.fromisoformat(fecha_cumplimiento.strip())
        except ValueError:
            return False, "Fecha de cumplimiento inválida."
    else:
        return False, "Tipo de fecha de cumplimiento no válido."

    if fecha_referencia is None:
        ref = date.today()
    elif isinstance(fecha_referencia, date):
        ref = fecha_referencia
    elif isinstance(fecha_referencia, str):
        try:
            ref = date.fromisoformat(fecha_referencia.strip())
        except ValueError:
            return False, "Fecha de referencia inválida."
    else:
        return False, "Tipo de fecha de referencia no válido."

    if fecha_obj > ref:
        return False, "No se puede registrar cumplimiento en fechas futuras."

    limite_inferior = ref - timedelta(days=VENTANA_RETROACTIVA_DIAS)
    if fecha_obj < limite_inferior:
        return (
            False,
            f"Máximo {VENTANA_RETROACTIVA_DIAS} días hacia atrás.",
        )

    return True, "Fecha válida para registro retroactivo."


def calcular_avance_meta_objetivo(
    acumulado: float,
    meta_objetivo: float,
    fecha_objetivo: date,
    fecha_actual=None,
) -> dict:
    """Calcula porcentaje alcanzado y días restantes para una meta."""
    if meta_objetivo <= 0:
        raise ValueError("meta_objetivo debe ser mayor que cero.")
    if not isinstance(fecha_objetivo, date):
        raise TypeError("fecha_objetivo debe ser un objeto date.")

    if fecha_actual is None:
        ref = date.today()
    elif isinstance(fecha_actual, date):
        ref = fecha_actual
    else:
        raise TypeError("fecha_actual debe ser date o None.")

    acumulado_limpio = max(0.0, float(acumulado))
    bruto = (acumulado_limpio / float(meta_objetivo)) * 100
    porcentaje = round(min(bruto, 100.0), 2)
    dias_restantes = (fecha_objetivo - ref).days

    return {
        "porcentaje_alcanzado": porcentaje,
        "dias_restantes": dias_restantes,
        "vencida": dias_restantes < 0 and porcentaje < 100.0,
    }


def puede_cambiar_estado_habito(
    estado_actual: str, nuevo_estado: str
) -> tuple[bool, str]:
    """Valida si la transición entre estados de un hábito es permitida."""
    actual = (estado_actual or "").strip().lower()
    nuevo = (nuevo_estado or "").strip().lower()

    if actual not in ESTADOS_HABITO:
        return False, "Estado actual del hábito no válido."
    if nuevo not in ESTADOS_HABITO:
        return False, "Nuevo estado del hábito no válido."
    if actual == nuevo:
        return False, "El hábito ya se encuentra en ese estado."
    if nuevo not in TRANSICIONES_PERMITIDAS[actual]:
        return False, f"No se puede cambiar de '{actual}' a '{nuevo}'."

    return True, f"Cambio de '{actual}' a '{nuevo}' permitido."


def obtener_mensaje_motivacional(
    racha_actual: int, hubo_recaida: bool = False
) -> str:
    """Entrega un mensaje de felicitación o aliento según racha."""
    if racha_actual < 0:
        raise ValueError("racha_actual no puede ser negativa.")
    if hubo_recaida and racha_actual == 0:
        return "Cada día es una nueva oportunidad: retoma hoy a tu ritmo."
    if racha_actual >= 30:
        return f"¡Increíble constancia! Llevas {racha_actual} días seguidos."
    if racha_actual >= 7:
        return f"¡Muy bien! Ya completaste {racha_actual} días seguidos."
    if racha_actual > 0:
        return f"Buen avance: llevas {racha_actual} día(s) de racha."
    return "Hoy es un buen momento para registrar tu primer paso."


def generar_resumen_semanal(estadisticas_habitos: list[dict]) -> dict:
    """Genera resumen semanal con logros y hábito de menor cumplimiento."""
    if not estadisticas_habitos:
        return {
            "logros": [],
            "habito_menor_cumplimiento": None,
            "sugerencia": "Crea un hábito y registra tu avance diario.",
        }

    ordenados = sorted(
        estadisticas_habitos,
        key=lambda item: float(item.get("porcentaje", 0.0)),
    )
    menor = ordenados[0]
    logros = [
        item["nombre"]
        for item in estadisticas_habitos
        if float(item.get("porcentaje", 0.0)) >= 80.0
    ]

    return {
        "logros": logros,
        "habito_menor_cumplimiento": menor["nombre"],
        "sugerencia": f"Ajusta el recordatorio de '{menor['nombre']}'.",
    }


# ---------------------------------------------------------------------------
# Funciones de negocio para el prototipo WellnessTech (persistencia real)
# ---------------------------------------------------------------------------

from ..auxiliares.validaciones import (
    validar_categoria_habito,
    validar_frecuencia_habito,
    validar_meta_habito,
    sanitizar_texto,
)
from ..datos.repo_habito import (
    eliminar_cumplimiento,
    eliminar_habito as repo_eliminar_habito,
    guardar_cumplimiento as repo_guardar_cumplimiento,
    guardar_habito as repo_guardar_habito,
    habito_por_id,
    habito_por_nombre,
    listado_cumplimientos,
    listado_habitos,
)
from ..modelos.habito import Habito


def crear_habito(
    cliente,
    nombre: str,
    categoria: str,
    frecuencia: str,
    meta,
    unidad: str = "",
    dias_especificos: str = "",
    descripcion: str = "",
):
    """Valida y persiste un hábito asociado a un cliente."""
    nombre_limpio, mensaje = sanitizar_texto(nombre, 100)
    if not nombre_limpio:
        print(f"No se pudo crear el hábito: {mensaje}")
        return None

    categoria_valida, mensaje = validar_categoria_habito(categoria)
    if not categoria_valida:
        print(f"No se pudo crear el hábito: {mensaje}")
        return None

    frecuencia_valida, mensaje = validar_frecuencia_habito(frecuencia)
    if not frecuencia_valida:
        print(f"No se pudo crear el hábito: {mensaje}")
        return None

    meta_valida, mensaje = validar_meta_habito(meta)
    if not meta_valida:
        print(f"No se pudo crear el hábito: {mensaje}")
        return None

    if frecuencia_valida == "dias_especificos":
        dias_limpios, mensaje = sanitizar_texto(dias_especificos, 20)
        if not dias_limpios:
            print("No se pudo crear el hábito: indique días (ej: lun,mie,vie).")
            return None
        dias_especificos = dias_limpios.lower()
    else:
        dias_especificos = None

    if habito_por_nombre(cliente, nombre_limpio):
        print("Ya existe un hábito con ese nombre para el cliente.")
        return None

    habito = Habito(
        cliente=cliente,
        nombre=nombre_limpio,
        descripcion=(descripcion or "").strip() or None,
        categoria=categoria_valida,
        frecuencia=frecuencia_valida,
        dias_especificos=dias_especificos,
        meta=meta_valida,
        unidad=(unidad or "").strip() or None,
        estado="activo",
        habito_habilitado=True,
    )
    if repo_guardar_habito(habito) == 1:
        print(f"Hábito '{habito.nombre}' creado con éxito (ID {habito.id_habito}).")
        return habito
    return None


def listar_habitos(cliente, incluir_eliminados: bool = False):
    return listado_habitos(cliente, incluir_eliminados=incluir_eliminados)


def obtener_habito(id_habito):
    return habito_por_id(id_habito)


def cambiar_estado_habito(habito: Habito, nuevo_estado: str):
    permitido, mensaje = puede_cambiar_estado_habito(habito.estado, nuevo_estado)
    if not permitido:
        print(f"No se puede cambiar el estado: {mensaje}")
        return None
    habito.estado = nuevo_estado.strip().lower()
    habito.habito_habilitado = habito.estado != "eliminado"
    if repo_guardar_habito(habito) == 1:
        print(f"Hábito '{habito.nombre}' ahora está '{habito.estado}'.")
        return habito
    return None


def eliminar_habito(habito: Habito):
    if habito is None:
        print("Hábito no encontrado.")
        return None
    if repo_eliminar_habito(habito) == 1:
        print(f"Hábito '{habito.nombre}' dado de baja (eliminado lógicamente).")
        return habito
    return None


def registrar_cumplimiento(
    habito: Habito, fecha_cumplimiento, cantidad=1, observacion: str = ""
):
    """Registra cumplimiento de hoy o fecha retroactiva (ventana de 7 días)."""
    if habito is None:
        print("Hábito no encontrado.")
        return None
    if habito.estado != "activo":
        print("Solo se puede registrar cumplimiento en hábitos activos.")
        return None

    valida, mensaje = es_fecha_retroactiva_valida(fecha_cumplimiento)
    if not valida:
        print(f"No se pudo registrar el cumplimiento: {mensaje}")
        return None

    if isinstance(fecha_cumplimiento, str):
        fecha_obj = date.fromisoformat(fecha_cumplimiento.strip())
    else:
        fecha_obj = fecha_cumplimiento

    cantidad_valida, mensaje = validar_meta_habito(cantidad)
    if not cantidad_valida:
        print(f"No se pudo registrar el cumplimiento: {mensaje}")
        return None

    observacion_limpia = (observacion or "").strip()[:255] or None
    registro = repo_guardar_cumplimiento(
        habito, fecha_obj, cantidad_valida, observacion_limpia
    )
    if registro is not None:
        print(
            f"Cumplimiento registrado para '{habito.nombre}' "
            f"el {fecha_obj.isoformat()}."
        )
    return registro


def quitar_cumplimiento(habito: Habito, fecha_cumplimiento):
    if isinstance(fecha_cumplimiento, str):
        try:
            fecha_cumplimiento = date.fromisoformat(fecha_cumplimiento.strip())
        except ValueError:
            print("Fecha inválida.")
            return 0
    eliminados = eliminar_cumplimiento(habito, fecha_cumplimiento)
    if eliminados:
        print("Cumplimiento eliminado.")
    else:
        print("No se encontró cumplimiento en esa fecha.")
    return eliminados


def obtener_rachas_habito(habito: Habito, fecha_referencia=None):
    fechas = [
        c.fecha_cumplimiento
        for c in listado_cumplimientos(habito)
    ]
    return calcular_rachas(fechas, fecha_referencia=fecha_referencia)


def obtener_vista_hoy(cliente, fecha_referencia=None):
    """Devuelve el avance diario del cliente para la fecha indicada."""
    ref = fecha_referencia or date.today()
    habitos = [h for h in listado_habitos(cliente) if h.estado == "activo"]
    detalle = []
    completados = 0

    for habito in habitos:
        fechas = {c.fecha_cumplimiento for c in listado_cumplimientos(habito)}
        cumplido = ref in fechas
        if cumplido:
            completados += 1
        detalle.append(
            {
                "id": habito.id_habito,
                "nombre": habito.nombre,
                "categoria": habito.categoria,
                "frecuencia": habito.frecuencia,
                "meta": float(habito.meta),
                "unidad": habito.unidad or "",
                "cumplido": cumplido,
            }
        )

    total = len(habitos)
    return {
        "fecha": ref.isoformat(),
        "completados": completados,
        "total_programados": total,
        "porcentaje": calcular_avance_diario(completados, total),
        "habitos": detalle,
    }


def obtener_resumen_habito(habito: Habito, fecha_referencia=None):
    ref = fecha_referencia or date.today()
    fechas = [c.fecha_cumplimiento for c in listado_cumplimientos(habito)]
    rachas = calcular_rachas(fechas, fecha_referencia=ref)
    logros = obtener_logros_racha(rachas["mejor_racha"])
    return {
        "habito": habito,
        "racha_actual": rachas["racha_actual"],
        "mejor_racha": rachas["mejor_racha"],
        "logros": logros,
        "mensaje": obtener_mensaje_motivacional(
            rachas["racha_actual"], hubo_recaida=rachas["mejor_racha"] > 0 and rachas["racha_actual"] == 0
        ),
    }


def obtener_resumen_semanal_cliente(cliente, fecha_referencia=None):
    ref = fecha_referencia or date.today()
    inicio = ref - timedelta(days=6)
    habitos = [h for h in listado_habitos(cliente) if h.estado != "eliminado"]
    estadisticas = []

    for habito in habitos:
        fechas = {
            c.fecha_cumplimiento
            for c in listado_cumplimientos(habito, desde=inicio, hasta=ref)
        }
        porcentaje = calcular_porcentaje_cumplimiento(len(fechas), 7)
        estadisticas.append({"nombre": habito.nombre, "porcentaje": porcentaje})

    return {
        "periodo": f"{inicio.isoformat()} a {ref.isoformat()}",
        "estadisticas": estadisticas,
        "resumen": generar_resumen_semanal(estadisticas),
    }
