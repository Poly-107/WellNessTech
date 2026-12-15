"""Protección de acceso: bloqueo temporal tras intentos fallidos (OWASP A07).

El conteo de intentos fallidos se mantiene por identificador normalizado
(RUT validado o texto en mayúsculas) y es reutilizable tanto por la interfaz
de consola como por la GUI.
"""
from datetime import datetime, timedelta

MAX_INTENTOS_FALLIDOS = 5
SEGUNDOS_BLOQUEO = 300  # 5 minutos

# estado interno: identificador -> {"fallos": int, "bloqueado_hasta": datetime}
_ESTADO_ACCESO: dict[str, dict] = {}


def _normalizar_identificador(identificador) -> str:
    if not isinstance(identificador, str):
        return ""
    return identificador.strip().upper()


def _ahora() -> datetime:
    return datetime.now()


def _limpiar_bloqueo_vencido(clave: str, estado: dict | None) -> dict | None:
    """Si el bloqueo ya expiró, reinicia el estado del identificador."""
    if not estado:
        return estado
    hasta = estado.get("bloqueado_hasta")
    if hasta is not None and _ahora() >= hasta:
        _ESTADO_ACCESO.pop(clave, None)
        return None
    return estado


def esta_bloqueado(identificador):
    """Devuelve (bloqueado, segundos_restantes, mensaje_controlado)."""
    clave = _normalizar_identificador(identificador)
    if not clave:
        return False, 0, ""
    estado = _limpiar_bloqueo_vencido(clave, _ESTADO_ACCESO.get(clave))
    if not estado or estado.get("bloqueado_hasta") is None:
        return False, 0, ""

    restante = max(0, int((estado["bloqueado_hasta"] - _ahora()).total_seconds()))
    if restante <= 0:
        _ESTADO_ACCESO.pop(clave, None)
        return False, 0, ""

    minutos = restante // 60
    segundos = restante % 60
    mensaje = (
        f"Acceso bloqueado temporalmente por intentos fallidos. "
        f"Reintente en {minutos} min {segundos} s."
    )
    return True, restante, mensaje


def registrar_intento_fallido(identificador):
    """Suma un fallo y bloquea al alcanzar MAX_INTENTOS_FALLIDOS.

    Devuelve (bloqueado, segundos_restantes, mensaje_controlado).
    """
    clave = _normalizar_identificador(identificador)
    if not clave:
        return False, 0, ""

    estado = _limpiar_bloqueo_vencido(clave, _ESTADO_ACCESO.get(clave))
    if estado is None:
        estado = {"fallos": 0, "bloqueado_hasta": None}

    estado["fallos"] += 1
    if estado["fallos"] >= MAX_INTENTOS_FALLIDOS:
        estado["bloqueado_hasta"] = _ahora() + timedelta(seconds=SEGUNDOS_BLOQUEO)
    _ESTADO_ACCESO[clave] = estado

    return esta_bloqueado(identificador)


def registrar_intento_exitoso(identificador):
    """Reinicia el contador de intentos fallidos tras un login exitoso."""
    clave = _normalizar_identificador(identificador)
    if clave:
        _ESTADO_ACCESO.pop(clave, None)


def reiniciar_estado_acceso(identificador=None):
    """Limpia el estado de bloqueo (útil para pruebas o desbloqueo manual)."""
    if identificador is None:
        _ESTADO_ACCESO.clear()
        return
    clave = _normalizar_identificador(identificador)
    if clave:
        _ESTADO_ACCESO.pop(clave, None)


def intentos_fallidos_restantes(identificador) -> int:
    """Devuelve cuántos intentos le quedan antes del bloqueo."""
    clave = _normalizar_identificador(identificador)
    estado = _ESTADO_ACCESO.get(clave)
    if not estado:
        return MAX_INTENTOS_FALLIDOS
    return max(0, MAX_INTENTOS_FALLIDOS - int(estado.get("fallos", 0)))
