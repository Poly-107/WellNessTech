"""Auditoría de acciones administrativas (OWASP A09 - Logging).

Registra acciones del administrador en la tabla ``auditoria_admin`` y en un
log de texto controlado en ``logs/auditoria.log``. Nunca guarda contraseñas
ni hashes: solo RUT del administrador, acción, detalle resumido y resultado.
"""
import logging
from datetime import datetime
from pathlib import Path

from ..datos.repo_auditoria import guardar_auditoria, listado_auditoria
from ..modelos.auditoria import AuditoriaAdmin

_LOGGER_NAME = "wellnesstech.auditoria"
_MAX_DETALLE = 500


def _ruta_log() -> Path:
    # logs/ en la raíz del proyecto (ignorado por Git)
    return Path(__file__).resolve().parent.parent.parent / "logs" / "auditoria.log"


def _obtener_logger() -> logging.Logger:
    logger = logging.getLogger(_LOGGER_NAME)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    try:
        ruta = _ruta_log()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(ruta, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        )
        logger.addHandler(handler)
    except Exception:
        # Si no se puede escribir el archivo, la auditoría en BD sigue operando.
        logger.addHandler(logging.NullHandler())
    return logger


def _sanitizar_detalle(detalle) -> str:
    texto = "" if detalle is None else str(detalle)
    texto = " ".join(texto.split())
    return texto[:_MAX_DETALLE]


def registrar_auditoria(rut_administrador: str, accion: str, detalle: str = "", exitoso: bool = True):
    """Persiste un evento de auditoría y lo replica en el log de texto."""
    rut = (rut_administrador or "").strip()[:12]
    accion_limpia = (accion or "").strip().upper()[:60]
    detalle_limpio = _sanitizar_detalle(detalle)

    registro = AuditoriaAdmin(
        fecha_hora=datetime.now(),
        rut_administrador=rut,
        accion=accion_limpia,
        detalle=detalle_limpio or None,
        exitoso=bool(exitoso),
    )
    resultado = guardar_auditoria(registro)

    try:
        _obtener_logger().info(
            "rut=%s accion=%s exitoso=%s detalle=%s",
            rut or "-",
            accion_limpia or "-",
            bool(exitoso),
            detalle_limpio or "-",
        )
    except Exception:
        pass

    return registro if resultado == 1 else None


def listar_auditoria(limite: int = 100):
    return listado_auditoria(limite=limite)
