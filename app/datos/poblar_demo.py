"""Script independiente para poblar la base de datos de WellnessTech con datos demo.

Uso (PowerShell):
    python -m app.datos.poblar_demo
    python app\\datos\\poblar_demo.py

- Usa exclusivamente la capa de negocio existente (crear_cliente, crear_habito,
  registrar_cumplimiento, cambiar_estado_habito) para que las contraseñas se
  cifren con PBKDF2 y se apliquen las validaciones reales.
- Es idempotente: omite limpiamente clientes/hábitos que ya existan.
- No modifica ninguna capa existente.
"""
import os
import sys
from datetime import date, timedelta

# Permite ejecutar tanto ``python app\datos\poblar_demo.py`` como
# ``python -m app.datos.poblar_demo``.
_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _RAIZ not in sys.path:
    sys.path.insert(0, _RAIZ)

from app.datos import cliente_por_rut
from app.datos.inicializar import inicializar_base_datos
from app.negocio import (
    cambiar_estado_habito,
    crear_cliente,
    crear_habito,
    registrar_cumplimiento,
)
from app.negocio.nego_habito import habito_por_nombre

CONTRASENA_DEMO = "Demo2026!"

# 6 usuarios de prueba (RUTs válidos módulo 11) -> 5 habilitados + 1 deshabilitado
USUARIOS_DEMO = [
    {
        "rut": "15.432.109-8",
        "nombre": "Camila",
        "apellido": "Fernandez",
        "correo": "camila.fernandez@wellnesstech.cl",
        "fecha_nacimiento": "14/05/1994",
        "habilitado": True,
    },
    {
        "rut": "17.890.542-2",
        "nombre": "Diego",
        "apellido": "Morales",
        "correo": "diego.morales@wellnesstech.cl",
        "fecha_nacimiento": "22/09/1990",
        "habilitado": True,
    },
    {
        "rut": "19.234.567-7",
        "nombre": "Valentina",
        "apellido": "Rojas",
        "correo": "valentina.rojas@wellnesstech.cl",
        "fecha_nacimiento": "03/02/2001",
        "habilitado": True,
    },
    {
        "rut": "16.550.821-1",
        "nombre": "Matias",
        "apellido": "Gonzalez",
        "correo": "matias.gonzalez@wellnesstech.cl",
        "fecha_nacimiento": "28/11/1987",
        "habilitado": True,
    },
    {
        "rut": "20.112.233-3",
        "nombre": "Sofia",
        "apellido": "Herrera",
        "correo": "sofia.herrera@wellnesstech.cl",
        "fecha_nacimiento": "09/07/1999",
        "habilitado": True,
    },
    {
        "rut": "18.340.571-3",
        "nombre": "Tomas",
        "apellido": "Silva",
        "correo": "tomas.silva@wellnesstech.cl",
        "fecha_nacimiento": "17/01/1996",
        "habilitado": False,
    },
]


def _plan_habitos(rut):
    """Devuelve la definición de hábitos y cumplimientos para cada usuario.

    Cada hábito incluye: sufijo, categoria, frecuencia, meta, unidad,
    dias_especificos, estado_final y una lista de offsets (días hacia atrás
    desde hoy, 0..7) para los que se registrará cumplimiento.
    """
    planes = {
        "15.432.109-8": [
            {"sufijo": "Beber 2L de agua", "categoria": "salud", "frecuencia": "diaria",
             "meta": 8, "unidad": "vasos", "offsets": [0, 1, 2, 3, 4, 5, 6], "estado": "activo"},
            {"sufijo": "Estudiar ingles 30 min", "categoria": "estudio", "frecuencia": "diaria",
             "meta": 30, "unidad": "min", "offsets": [0, 1, 3, 4, 5], "estado": "activo"},
            {"sufijo": "Caminar 30 min", "categoria": "salud", "frecuencia": "dias_especificos",
             "meta": 1, "unidad": "sesion", "dias": "lun,mie,vie", "offsets": [0, 2, 4], "estado": "activo"},
            {"sufijo": "Meditar 10 min", "categoria": "bienestar", "frecuencia": "diaria",
             "meta": 10, "unidad": "min", "offsets": [], "estado": "pausado"},
        ],
        "17.890.542-2": [
            {"sufijo": "Leer 20 paginas", "categoria": "estudio", "frecuencia": "diaria",
             "meta": 20, "unidad": "paginas", "offsets": [0, 1, 2, 5, 6], "estado": "activo"},
            {"sufijo": "Planificar la semana", "categoria": "productividad", "frecuencia": "semanal",
             "meta": 3, "unidad": "tareas", "offsets": [1, 3, 5], "estado": "activo"},
            {"sufijo": "Dormir 7 horas", "categoria": "salud", "frecuencia": "diaria",
             "meta": 7, "unidad": "horas", "offsets": [0, 2, 6], "estado": "archivado"},
        ],
        "19.234.567-7": [
            {"sufijo": "Rutina de estiramientos", "categoria": "salud", "frecuencia": "diaria",
             "meta": 15, "unidad": "min", "offsets": [0, 1, 2, 3, 4], "estado": "activo"},
            {"sufijo": "Repasar apuntes", "categoria": "estudio", "frecuencia": "dias_especificos",
             "meta": 1, "unidad": "sesion", "dias": "mar,jue", "offsets": [0, 2, 4, 6], "estado": "activo"},
            {"sufijo": "Escribir journal", "categoria": "bienestar", "frecuencia": "diaria",
             "meta": 1, "unidad": "registro", "offsets": [0, 3], "estado": "activo"},
        ],
        "16.550.821-1": [
            {"sufijo": "Inbox cero", "categoria": "productividad", "frecuencia": "diaria",
             "meta": 1, "unidad": "buzon", "offsets": [0, 1, 2, 4], "estado": "activo"},
            {"sufijo": "Alimentacion saludable", "categoria": "salud", "frecuencia": "diaria",
             "meta": 3, "unidad": "comidas", "offsets": [0, 1, 3, 5], "estado": "activo"},
            {"sufijo": "Cuestionario de repaso", "categoria": "estudio", "frecuencia": "semanal",
             "meta": 2, "unidad": "cuestionarios", "offsets": [], "estado": "pausado"},
        ],
        "20.112.233-3": [
            {"sufijo": "Yoga 20 min", "categoria": "bienestar", "frecuencia": "diaria",
             "meta": 20, "unidad": "min", "offsets": [0, 1, 2, 3, 4, 5], "estado": "activo"},
            {"sufijo": "Repasar vocabulario", "categoria": "estudio", "frecuencia": "diaria",
             "meta": 15, "unidad": "min", "offsets": [0, 1, 4], "estado": "activo"},
            {"sufijo": "Organizar prioridades", "categoria": "productividad", "frecuencia": "dias_especificos",
             "meta": 1, "unidad": "lista", "dias": "lun,mar,mie,jue,vie", "offsets": [0, 2, 4, 6], "estado": "activo"},
        ],
        "18.340.571-3": [
            {"sufijo": "Beber agua", "categoria": "salud", "frecuencia": "diaria",
             "meta": 6, "unidad": "vasos", "offsets": [], "estado": "activo"},
            {"sufijo": "Meditar al despertar", "categoria": "bienestar", "frecuencia": "diaria",
             "meta": 5, "unidad": "min", "offsets": [], "estado": "activo"},
        ],
    }
    return planes.get(rut, [])


def _nombre_habito(usuario, sufijo):
    """Prefija el nombre del hábito con el nombre del usuario para evitar
    colisiones cuando la base se comparte entre cuentas demo."""
    return f"{usuario['nombre']} - {sufijo}"


def _fijar_estado_cuenta(cliente, habilitado):
    """Ajusta el flag ``cliente_habilitado`` sin tocar la capa de negocio."""
    from app.modelos.cliente import Cliente

    registrado = Cliente.get_or_none(Cliente.id_cliente == cliente.id_cliente)
    if registrado is None:
        return
    if bool(registrado.cliente_habilitado) != bool(habilitado):
        registrado.cliente_habilitado = bool(habilitado)
        registrado.save()


def poblar():
    inicializar_base_datos()
    print("=== Poblando base de datos WellnessTech (datos demo) ===")

    resumen = []

    for usuario in USUARIOS_DEMO:
        rut = usuario["rut"]

        # 1) Usuario (idempotente)
        existente = cliente_por_rut(rut)
        if existente is not None:
            cliente = existente
            estado_cliente = "ya existía (omitido)"
        else:
            cliente = crear_cliente(
                rut,
                usuario["nombre"],
                usuario["apellido"],
                usuario["correo"],
                usuario["fecha_nacimiento"],
                CONTRASENA_DEMO,
            )
            if cliente is None:
                print(f"  [!] No se pudo crear el usuario {rut}; se omite.")
                continue
            estado_cliente = "creado"

        # 2) Estado de la cuenta según el requisito (5 habilitados + 1 deshabilitado)
        _fijar_estado_cuenta(cliente, usuario["habilitado"])
        cliente = cliente_por_rut(rut)

        # 3) Hábitos + cumplimientos (idempotente)
        hoy = date.today()
        creados_habitos = 0
        omitidos_habitos = 0
        for definicion in _plan_habitos(rut):
            nombre_habito = _nombre_habito(usuario, definicion["sufijo"])
            habito = habito_por_nombre(cliente, nombre_habito)

            if habito is None:
                habito = crear_habito(
                    cliente,
                    nombre_habito,
                    definicion["categoria"],
                    definicion["frecuencia"],
                    definicion["meta"],
                    unidad=definicion.get("unidad", ""),
                    dias_especificos=definicion.get("dias", ""),
                )
                if habito is None:
                    continue
                creados_habitos += 1
            else:
                omitidos_habitos += 1

            # Cumplimientos: solo en fechas recientes válidas (ventana 7 días)
            # y solo si el hábito está activo (en re-ejecuciones puede estar
            # pausado/archivado).
            if habito.estado == "activo":
                for offset in definicion.get("offsets", []):
                    if offset < 0 or offset > 7:
                        continue
                    fecha = hoy - timedelta(days=offset)
                    registrar_cumplimiento(
                        habito,
                        fecha,
                        definicion["meta"],
                        f"registro demo {fecha.isoformat()}",
                    )

            # Estado final (pausado/archivado) si corresponde
            estado_final = definicion.get("estado", "activo")
            if estado_final != "activo" and habito.estado == "activo":
                cambiar_estado_habito(habito, estado_final)

        resumen.append(
            {
                "rut": cliente.rut_cliente,
                "nombre": f"{cliente.nombre_cliente} {cliente.apellido_cliente}",
                "estado": "Habilitado" if cliente.cliente_habilitado else "Deshabilitado",
                "cliente_nuevo": estado_cliente,
                "habitos_creados": creados_habitos,
                "habitos_omitidos": omitidos_habitos,
            }
        )

    # 4) Resumen final
    print("\n=== RESUMEN DE USUARIOS DEMO ===")
    print(
        f"{'RUT':<14} {'NOMBRE':<26} {'ESTADO':<14} {'HÁBITOS':<10} {'CONTRASEÑA':<12}"
    )
    print("-" * 80)
    for item in resumen:
        habitos_txt = (
            f"{item['habitos_creados']} nuevos"
            if item["habitos_omitidos"] == 0
            else f"{item['habitos_creados']} nuevos, {item['habitos_omitidos']} omit."
        )
        print(
            f"{item['rut']:<14} {item['nombre']:<26} {item['estado']:<14} "
            f"{habitos_txt:<10} {CONTRASENA_DEMO:<12}"
        )

    print("\nContraseña de prueba para todas las cuentas demo:", CONTRASENA_DEMO)
    print("Nota: las contraseñas quedan cifradas con PBKDF2 (no se almacenan en texto plano).")
    print(
        "\nComandos PowerShell recomendados:\n"
        "  python app\\datos\\poblar_demo.py\n"
        "  python -m app.datos.poblar_demo\n"
        "  python -m unittest discover -s tests -v"
    )


if __name__ == "__main__":
    poblar()
