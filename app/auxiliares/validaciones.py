import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

CATEGORIAS_HABITO = ("salud", "estudio", "productividad", "bienestar")
FRECUENCIAS_HABITO = ("diaria", "dias_especificos", "semanal")


def validar_correo(correo: str):
    if not isinstance(correo, str):
        return "", "Formato de correo incorrecto"

    correo_limpio = correo.strip().lower()
    patron_correo = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    if not re.match(patron_correo, correo_limpio):
        return "", "Formato de correo incorrecto"

    return correo_limpio, "Formato de correo correcto"


def validar_contrasena(contrasena: str):
    if not isinstance(contrasena, str) or not contrasena.strip():
        return None, "La contraseña es obligatoria."

    if len(contrasena) < 8:
        return None, "La contraseña debe tener al menos 8 caracteres."

    return contrasena, "Contraseña válida."


def validar_categoria_habito(categoria: str):
    if not isinstance(categoria, str) or not categoria.strip():
        return None, "La categoría es obligatoria."

    categoria_limpia = categoria.strip().lower()
    if categoria_limpia not in CATEGORIAS_HABITO:
        return (
            None,
            "Categoría no válida. "
            "Use: salud, estudio, productividad o bienestar.",
        )

    return categoria_limpia, "Categoría válida."


def validar_frecuencia_habito(frecuencia: str):
    if not isinstance(frecuencia, str) or not frecuencia.strip():
        return None, "La frecuencia es obligatoria."

    frecuencia_limpia = frecuencia.strip().lower()
    if frecuencia_limpia not in FRECUENCIAS_HABITO:
        return (
            None,
            "Frecuencia no válida. Use: diaria, dias_especificos o semanal.",
        )

    return frecuencia_limpia, "Frecuencia válida."


def validar_meta_habito(valor):
    if isinstance(valor, bool) or valor is None:
        return None, "La meta debe ser un número positivo."

    texto = str(valor).strip().replace(",", ".")
    if not texto:
        return None, "La meta es obligatoria."

    try:
        meta = Decimal(texto)
    except InvalidOperation:
        return None, "La meta debe ser numérica."

    if not meta.is_finite() or meta <= 0:
        return None, "La meta debe ser mayor que cero."

    return meta, "Meta válida."


def sanitizar_texto(texto, max_largo: int = 100):
    """Limpia espacios y caracteres de control de una entrada de texto."""
    if not isinstance(texto, str):
        return None, "El valor debe ser texto."

    limpio = "".join(
        caracter for caracter in texto if caracter.isprintable()
    )
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if not limpio:
        return None, "El campo es obligatorio."
    if len(limpio) > max_largo:
        return None, f"Máximo {max_largo} caracteres."

    return limpio, "Texto válido."


def validar_rut(rut):
    """Valida y normaliza un RUT chileno con dígito verificador."""
    if not isinstance(rut, str):
        return "", "RUT inválido."

    limpio = rut.replace(".", "").replace("-", "").replace(" ", "").upper()
    if not re.match(r"^\d{7,8}[0-9K]$", limpio):
        return "", "Formato de RUT inválido (ej: 12.345.678-5)."

    cuerpo = limpio[:-1]
    dv_ingresado = limpio[-1]
    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1

    resto = 11 - (suma % 11)
    if resto == 11:
        dv_esperado = "0"
    elif resto == 10:
        dv_esperado = "K"
    else:
        dv_esperado = str(resto)

    if dv_ingresado != dv_esperado:
        return "", "Dígito verificador de RUT incorrecto."

    cuerpo_formateado = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo_formateado}-{dv_esperado}", "RUT válido."


def validar_fecha_nacimiento(fecha):
    """Valida una fecha dd/mm/yyyy, no futura y con edad razonable."""
    if not isinstance(fecha, str):
        return "", "Fecha inválida."

    try:
        fecha_obj = datetime.strptime(fecha.strip(), "%d/%m/%Y").date()
    except ValueError:
        return "", "Formato de fecha inválido (dd/mm/yyyy)."

    hoy = date.today()
    if fecha_obj > hoy:
        return "", "La fecha de nacimiento no puede ser futura."
    if fecha_obj.year < 1900:
        return "", "Fecha de nacimiento fuera de rango."

    return fecha_obj.strftime("%d/%m/%Y"), "Fecha válida."
