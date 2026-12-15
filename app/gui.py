"""Interfaz gráfica de escritorio (Tkinter) para el prototipo WellnessTech.

Todas las operaciones pasan por las funciones existentes de ``app.negocio`` y
``app.datos``. Solo se usa la biblioteca estándar (Tkinter).
"""
import contextlib
import io
import sys
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

# Permite ejecutar tanto ``python app\gui.py`` como ``python -m app.gui``.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.auxiliares import (
    CATEGORIAS_HABITO,
    FRECUENCIAS_HABITO,
    validar_contrasena,
    validar_correo,
    validar_fecha_nacimiento,
    validar_rut,
)
from app.datos import listado_clientes
from app.datos.inicializar import inicializar_base_datos
from app.negocio import (
    autenticar_cliente,
    cambiar_estado_cuenta,
    cambiar_estado_habito,
    crear_cliente,
    crear_habito,
    eliminar_habito,
    es_administrador,
    existe_algun_cliente,
    listar_auditoria,
    listar_habitos,
    listar_usuarios_admin,
    obtener_habito,
    obtener_mensaje_bloqueo,
    obtener_resumen_habito,
    obtener_resumen_semanal_cliente,
    obtener_vista_hoy,
    quitar_cumplimiento,
    registrar_cumplimiento,
)

# --- Paleta (adaptada del mockup: crema + lavanda sobria) ------------------
SIDEBAR_INICIO = (0xEA, 0xE4, 0xF7)
SIDEBAR_FIN = (0xC8, 0xB9, 0xE8)
SIDEBAR_INICIO_HEX = "#EAE4F7"
SIDEBAR_FIN_HEX = "#C8B9E8"
SIDEBAR_TEXTO = "#2D2542"

FONDO = "#FAF7F0"
TARJETA = "#FFFDF8"
BORDE = "#E6DEC8"
TEXTO = "#2B2927"
TEXTO_SUAVE = "#6F6878"

ACENTO = "#7B68AE"
ACENTO_OSCURO = "#62508F"
ACENTO_SUAVE = "#F1ECF8"
ACENTO_TEXTO = "#FFFFFF"
ERROR = "#A5484F"
ERROR_SUAVE = "#F9E8E9"
EXITO = "#2F7D5D"
EXITO_SUAVE = "#E8F4EE"
AMBAR = "#A86A12"
AMBAR_SUAVE = "#FBF1DC"

ANCHO_SIDEBAR = 210
SECCIONES_PROTEGIDAS = ("hoy", "habitos", "seguimiento")
SECCIONES_ADMIN = ("admin",)
SECCIONES_PRIVADAS = SECCIONES_PROTEGIDAS + SECCIONES_ADMIN
# Rutas/aliases aceptados por ``navegar`` (se normalizan a una sección interna).
RUTAS_SECCION = {
    "hoy": "hoy",
    "/hoy": "hoy",
    "habitos": "habitos",
    "hábitos": "habitos",
    "/habitos": "habitos",
    "seguimiento": "seguimiento",
    "/seguimiento": "seguimiento",
    "admin": "admin",
    "administracion": "admin",
    "administración": "admin",
    "/admin": "admin",
    "acceso": "acceso",
    "/acceso": "acceso",
    "login": "acceso",
}


# --- Estilos ttk ------------------------------------------------------------
def _familia_base(root) -> str:
    """Elige una familia tipográfica moderna disponible con fallback seguro."""
    disponibles = set(tkfont.families(root))
    for familia in ("Segoe UI", "Calibri", "DejaVu Sans", "Helvetica"):
        if familia in disponibles:
            return familia
    return "TkDefaultFont"


def configurar_estilos(root) -> str:
    """Configura ttk.Style (tema clam) y estiliza los widgets de ttk."""
    familia = _familia_base(root)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        background=TARJETA,
        fieldbackground=TARJETA,
        foreground=TEXTO,
        bordercolor=BORDE,
        rowheight=32,
        font=(familia, 10),
        borderwidth=0,
        relief="flat",
    )
    style.configure(
        "Treeview.Heading",
        background=ACENTO_SUAVE,
        foreground=SIDEBAR_TEXTO,
        font=(familia, 9, "bold"),
        relief="flat",
        padding=(10, 9),
        borderwidth=0,
    )
    style.map("Treeview.Heading", background=[("active", "#E4D9F5")])
    style.map(
        "Treeview",
        background=[("selected", ACENTO)],
        foreground=[("selected", ACENTO_TEXTO)],
    )
    style.configure(
        "TCombobox",
        padding=6,
        fieldbackground=TARJETA,
        background=TARJETA,
        foreground=TEXTO,
        bordercolor=BORDE,
        lightcolor=BORDE,
        darkcolor=BORDE,
        arrowcolor=ACENTO_OSCURO,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", TARJETA)],
        selectbackground=[("readonly", TARJETA)],
        selectforeground=[("readonly", TEXTO)],
    )
    style.configure(
        "Vertical.TScrollbar",
        background="#EDE7F5",
        troughcolor=TARJETA,
        bordercolor=TARJETA,
        arrowcolor=ACENTO_OSCURO,
    )
    return familia


# --- Helpers visuales -------------------------------------------------------
def _interpolar_color(inicio, fin, factor):
    """Interpola dos colores RGB y los devuelve en formato #RRGGBB."""
    factor = max(0.0, min(1.0, factor))
    r, g, b = (
        round(inicio[i] + (fin[i] - inicio[i]) * factor) for i in range(3)
    )
    return f"#{r:02X}{g:02X}{b:02X}"


def crear_degradado_lavanda(canvas: tk.Canvas, ancho: int, alto: int) -> None:
    """Dibuja un degradado vertical línea a línea interpolando RGB."""
    if alto <= 0 or ancho <= 0:
        return
    for fila in range(alto):
        color = _interpolar_color(
            SIDEBAR_INICIO, SIDEBAR_FIN, fila / max(1, alto - 1)
        )
        canvas.create_line(0, fila, ancho, fila, fill=color, width=1)


def _capturar(funcion, *args, **kwargs):
    """Ejecuta una función de negocio capturando su salida de consola."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        resultado = funcion(*args, **kwargs)
    mensaje = buffer.getvalue().strip()
    return resultado, mensaje


def _estilo_boton(variante: str = "primario") -> dict:
    """Devuelve kwargs comunes para botones planos según su variante."""
    base = dict(
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        padx=14,
        pady=8,
    )
    if variante == "primario":
        base.update(
            bg=ACENTO,
            fg=ACENTO_TEXTO,
            activebackground=ACENTO_OSCURO,
            activeforeground=ACENTO_TEXTO,
        )
    elif variante == "secundario":
        base.update(
            bg=TARJETA,
            fg=SIDEBAR_TEXTO,
            activebackground=ACENTO_SUAVE,
            activeforeground=SIDEBAR_TEXTO,
            highlightthickness=1,
            highlightbackground=BORDE,
        )
    elif variante == "peligro":
        base.update(
            bg=TARJETA,
            fg=ERROR,
            activebackground=ERROR_SUAVE,
            activeforeground=ERROR,
            highlightthickness=1,
            highlightbackground="#E9C9CC",
        )
    elif variante == "enlace":
        base.update(
            bg=TARJETA,
            fg=ACENTO_OSCURO,
            activebackground=TARJETA,
            activeforeground=ACENTO,
            padx=0,
            pady=0,
        )
    return base


def _crear_tabla(contenedor, columnas, alto=10):
    """Crea un ttk.Treeview estilizado con scrollbar y filas alternadas.

    ``columnas`` es una lista de tuplas (id, etiqueta, ancho, anchor).
    Devuelve el widget Treeview.
    """
    arbol = ttk.Treeview(
        contenedor,
        columns=[c[0] for c in columnas],
        show="headings",
        height=alto,
        selectmode="browse",
    )
    for id_col, etiqueta, ancho, anchor in columnas:
        arbol.heading(id_col, text=etiqueta, anchor=anchor)
        arbol.column(id_col, width=ancho, minwidth=50, anchor=anchor)

    arbol.tag_configure("par", background=TARJETA)
    arbol.tag_configure("impar", background=FONDO)
    arbol.tag_configure("vacio", foreground=TEXTO_SUAVE)

    barra = ttk.Scrollbar(contenedor, orient="vertical", command=arbol.yview)
    arbol.configure(yscrollcommand=barra.set)
    arbol.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(4, 10))
    barra.pack(side="right", fill="y", padx=(0, 10), pady=(4, 10))
    return arbol


def _llenar_tabla(arbol, filas, texto_vacio=""):
    """Reemplaza el contenido de la tabla aplicando filas alternadas."""
    for item in arbol.get_children():
        arbol.delete(item)
    if not filas and texto_vacio:
        arbol.insert("", tk.END, values=("", texto_vacio), tags=("vacio",))
        return
    for indice, fila in enumerate(filas):
        etiqueta = "par" if indice % 2 == 0 else "impar"
        if isinstance(fila, dict):
            iid = fila.get("iid")
            kwargs = {"iid": iid} if iid is not None else {}
            arbol.insert(
                "",
                tk.END,
                values=fila["values"],
                tags=(etiqueta,),
                **kwargs,
            )
        else:
            arbol.insert("", tk.END, values=fila, tags=(etiqueta,))


def _estado_habito_colores(estado: str):
    """Devuelve (texto, fondo, color) para un estado de hábito."""
    datos = {
        "activo": ("Activo", EXITO_SUAVE, EXITO),
        "pausado": ("Pausado", AMBAR_SUAVE, AMBAR),
        "archivado": ("Archivado", ACENTO_SUAVE, ACENTO_OSCURO),
        "eliminado": ("Eliminado", ERROR_SUAVE, ERROR),
    }
    return datos.get(estado, (estado.title(), ACENTO_SUAVE, TEXTO))


class AplicacionWellnessTech(tk.Tk):
    """Ventana principal de WellnessTech con control de acceso por rol."""

    def __init__(self):
        super().__init__()
        self.title("WellnessTech - Seguimiento de Hábitos")
        self.geometry("1320x820")
        self.minsize(1220, 760)
        self.configure(bg=FONDO)

        self.familia = configurar_estilos(self)

        self.cliente_actual = None
        self._frames = {}
        self._botones_nav = {}
        self._posiciones_nav = {}
        self._seccion_actual = None
        self._modal_activo = None

        self._construir_layout()

        inicializar_base_datos()
        self._mostrar_frame("acceso")

    # -- Estructura general -------------------------------------------------
    def _construir_layout(self):
        self.sidebar = tk.Canvas(
            self,
            width=ANCHO_SIDEBAR,
            highlightthickness=0,
            bg=SIDEBAR_FIN_HEX,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.bind(
            "<Configure>",
            lambda _e: self._redibujar_sidebar(),
        )

        self._titulo_sidebar = tk.Label(
            self.sidebar,
            text="WellnessTech",
            bg=SIDEBAR_INICIO_HEX,
            fg=SIDEBAR_TEXTO,
            font=(self.familia, 15, "bold"),
        )
        self._titulo_sidebar.place(x=22, y=28)

        self._subtitulo_sidebar = tk.Label(
            self.sidebar,
            text="Seguimiento de hábitos",
            bg=SIDEBAR_INICIO_HEX,
            fg=SIDEBAR_TEXTO,
            font=(self.familia, 9),
        )
        self._subtitulo_sidebar.place(x=22, y=58)

        self._crear_boton_nav("hoy", "Hoy", 124, self._ir_hoy)
        self._crear_boton_nav("habitos", "Hábitos", 172, self._ir_habitos)
        self._crear_boton_nav(
            "seguimiento", "Seguimiento", 220, self._ir_seguimiento
        )
        self._crear_boton_nav("admin", "Administración", 268, self._ir_admin)

        self._bloque_sesion = tk.Frame(self.sidebar, bg=SIDEBAR_FIN_HEX)
        self._bloque_sesion.place(
            x=14, y=600, width=ANCHO_SIDEBAR - 28, height=190
        )

        self.contenedor = tk.Frame(self, bg=FONDO)
        self.contenedor.pack(side="left", fill="both", expand=True)

        self._frames = {
            "acceso": PantallaAcceso(self.contenedor, self),
            "hoy": PantallaHoy(self.contenedor, self),
            "habitos": PantallaHabitos(self.contenedor, self),
            "seguimiento": PantallaSeguimiento(self.contenedor, self),
            "admin": PantallaAdministracion(self.contenedor, self),
        }

        self._actualizar_navegacion()

    def _redibujar_sidebar(self):
        self.sidebar.delete("fondo")
        alto = max(1, self.sidebar.winfo_height())
        for fila in range(alto):
            color = _interpolar_color(
                SIDEBAR_INICIO, SIDEBAR_FIN, fila / max(1, alto - 1)
            )
            self.sidebar.create_line(
                0, fila, ANCHO_SIDEBAR, fila, fill=color, width=1, tags="fondo"
            )
        self.sidebar.tag_lower("fondo")

    def _crear_boton_nav(self, clave, texto, y, comando):
        boton = tk.Button(
            self.sidebar,
            text=texto,
            command=comando,
            anchor="w",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=18,
            pady=8,
            bg=SIDEBAR_INICIO_HEX,
            fg=SIDEBAR_TEXTO,
            activebackground=ACENTO,
            activeforeground=ACENTO_TEXTO,
            font=(self.familia, 10, "bold"),
            cursor="hand2",
        )
        self._botones_nav[clave] = boton
        self._posiciones_nav[clave] = y
        boton.place(x=14, y=y, width=ANCHO_SIDEBAR - 28, height=40)

    # -- Reglas de visibilidad/rol -----------------------------------------
    def _rol_actual(self) -> str:
        if self.cliente_actual is None:
            return "Invitado"
        return (
            "Administrador"
            if es_administrador(self.cliente_actual.rut_cliente)
            else "Usuario"
        )

    def es_admin(self) -> bool:
        return self._rol_actual() == "Administrador"

    def esta_autenticado(self) -> bool:
        return self.cliente_actual is not None

    def _seccion_permitida(self, clave: str) -> bool:
        """Regla única de autorización para vistas internas."""
        if clave == "acceso":
            return not self.esta_autenticado()
        if clave in SECCIONES_PROTEGIDAS:
            return self.esta_autenticado()
        if clave in SECCIONES_ADMIN:
            return self.esta_autenticado() and self.es_admin()
        return False

    def _actualizar_navegacion(self):
        """Muestra u oculta botones según sesión/rol y pinta el bloque de sesión."""
        if not self.esta_autenticado():
            # Sin sesión: no se muestran accesos privados.
            for boton in self._botones_nav.values():
                boton.place_forget()
        else:
            for clave, boton in self._botones_nav.items():
                permitida = self._seccion_permitida(clave)
                if not permitida:
                    # Ocultar del todo (no solo deshabilitar) según el rol.
                    boton.place_forget()
                    continue
                activa = clave == self._seccion_actual
                boton.configure(
                    state="normal",
                    bg=ACENTO if activa else SIDEBAR_INICIO_HEX,
                    fg=ACENTO_TEXTO if activa else SIDEBAR_TEXTO,
                )
                boton.place(
                    x=14,
                    y=self._posiciones_nav.get(clave, 0),
                    width=ANCHO_SIDEBAR - 28,
                    height=40,
                )
                boton.lift()

        for hijo in self._bloque_sesion.winfo_children():
            hijo.destroy()

        if not self.esta_autenticado():
            tk.Label(
                self._bloque_sesion,
                text="Sin sesión",
                bg=SIDEBAR_FIN_HEX,
                fg=SIDEBAR_TEXTO,
                font=(self.familia, 10, "bold"),
                anchor="w",
            ).pack(fill="x", pady=(0, 2))
            tk.Label(
                self._bloque_sesion,
                text="Inicie sesión para acceder\na sus hábitos.",
                bg=SIDEBAR_FIN_HEX,
                fg=SIDEBAR_TEXTO,
                font=(self.familia, 9),
                anchor="w",
                justify="left",
                wraplength=ANCHO_SIDEBAR - 36,
            ).pack(fill="x", pady=(0, 10))
            tk.Button(
                self._bloque_sesion,
                text="Iniciar sesión",
                command=self.abrir_login,
                font=(self.familia, 9, "bold"),
                width=ANCHO_SIDEBAR - 46,
                **_estilo_boton("secundario"),
            ).pack(fill="x")
            return

        tk.Label(
            self._bloque_sesion,
            text=f"{self.cliente_actual.nombre_cliente} "
            f"{self.cliente_actual.apellido_cliente}",
            bg=SIDEBAR_FIN_HEX,
            fg=SIDEBAR_TEXTO,
            font=(self.familia, 10, "bold"),
            anchor="w",
            justify="left",
            wraplength=ANCHO_SIDEBAR - 36,
        ).pack(fill="x", pady=(0, 2))
        tk.Label(
            self._bloque_sesion,
            text=f"Rol: {self._rol_actual()}",
            bg=SIDEBAR_FIN_HEX,
            fg=SIDEBAR_TEXTO,
            font=(self.familia, 9),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))
        tk.Button(
            self._bloque_sesion,
            text="Cerrar sesión",
            command=self.cerrar_sesion,
            font=(self.familia, 9, "bold"),
            **_estilo_boton("secundario"),
        ).pack(fill="x")

    # -- Navegación y autorización -----------------------------------------
    def navegar(self, ruta: str):
        """Ruta pública (acepta alias como ``/admin``) con control de acceso."""
        clave = RUTAS_SECCION.get(str(ruta).strip().lower())
        if clave is None:
            messagebox.showinfo(
                "Sección no encontrada",
                "La sección solicitada no existe.",
                parent=self,
            )
            return False
        return self._mostrar_protegida(clave)

    def _mostrar_protegida(self, clave: str) -> bool:
        if clave == "acceso":
            if self.esta_autenticado():
                return self._mostrar_frame("hoy")
            return self._mostrar_frame("acceso")

        if not self._seccion_permitida(clave):
            if clave in SECCIONES_ADMIN:
                mensaje = (
                    "Esta sección es exclusiva para administradores."
                    if self.esta_autenticado()
                    else "Debe iniciar sesión para continuar."
                )
            else:
                mensaje = "Debe iniciar sesión para continuar."
            messagebox.showinfo("Acceso restringido", mensaje, parent=self)
            return self._mostrar_frame(
                "hoy" if self.esta_autenticado() else "acceso"
            )
        return self._mostrar_frame(clave)

    def mostrar_seccion(self, clave):
        """Compatibilidad con pruebas/llamadas existentes."""
        return self._mostrar_protegida(clave)

    def _mostrar_frame(self, clave):
        if clave not in self._frames:
            return False
        for frame in self._frames.values():
            frame.pack_forget()
        self._frames[clave].pack(fill="both", expand=True)
        self._seccion_actual = clave
        self._frames[clave].al_mostrar()
        self._actualizar_navegacion()
        return True

    def _ir_hoy(self):
        self._mostrar_protegida("hoy")

    def _ir_habitos(self):
        self._mostrar_protegida("habitos")

    def _ir_seguimiento(self):
        self._mostrar_protegida("seguimiento")

    def _ir_admin(self):
        self._mostrar_protegida("admin")

    # -- Sesión y modales ---------------------------------------------------
    def sesion_iniciada(self, cliente):
        self.cliente_actual = cliente
        self._cerrar_modal()
        self._mostrar_frame("hoy")

    def cerrar_sesion(self):
        self.cliente_actual = None
        self._mostrar_frame("acceso")

    def abrir_login(self):
        if self.esta_autenticado():
            return self._mostrar_frame("hoy")
        return self._abrir_modal("Iniciar sesión", ModaLogin, ancho=380)

    def _abrir_modal(self, titulo, clase_contenido, ancho=420, **kwargs):
        self._cerrar_modal()
        modal = _Modal(self, titulo, ancho=ancho)
        contenido = clase_contenido(modal.cuerpo, self, **kwargs)
        contenido.pack(fill="both", expand=True, padx=26, pady=22)
        self._modal_activo = (modal, contenido)
        return modal

    def _cerrar_modal(self):
        if self._modal_activo is None:
            return
        modal, _ = self._modal_activo
        try:
            modal.destroy()
        except tk.TclError:
            pass
        self._modal_activo = None


class _Modal(tk.Toplevel):
    """Diálogo modal centrado sobre la ventana principal (estilo mockup)."""

    def __init__(self, app, titulo, ancho=420):
        super().__init__(app)
        self.app = app
        self.title(titulo)
        self.configure(bg=TARJETA)
        self.resizable(False, False)
        self.transient(app)
        try:
            self.grab_set()
        except tk.TclError:
            pass

        self._ancho = ancho
        self._arranque_alto = 100

        self.encabezado = tk.Frame(self, bg=TARJETA)
        self.encabezado.pack(fill="x", padx=26, pady=(22, 0))
        tk.Label(
            self.encabezado,
            text=titulo,
            bg=TARJETA,
            fg=TEXTO,
            font=(app.familia, 14, "bold"),
        ).pack(side="left")

        self.cuerpo = tk.Frame(self, bg=TARJETA)
        self.cuerpo.pack(fill="both", expand=True)

        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(10, self._centrar)

    def _centrar(self):
        try:
            self.update_idletasks()
            alto = max(self.winfo_reqheight(), self._arranque_alto)
            app = self.app
            x = app.winfo_rootx() + (app.winfo_width() - self._ancho) // 2
            y = app.winfo_rooty() + (app.winfo_height() - alto) // 2
            self.geometry(
                f"{self._ancho}x{alto}+{max(0, x)}+{max(0, y)}"
            )
        except tk.TclError:
            pass


def _campo_form(padre, familia, etiqueta, entrada, mostrar=None):
    """Construye etiqueta + campo con estilo sobrio (tipo input del mockup)."""
    tk.Label(
        padre,
        text=etiqueta,
        bg=TARJETA,
        fg=TEXTO_SUAVE,
        font=(familia, 9),
    ).pack(anchor="w", pady=(0, 4))
    entrada.configure(
        font=(familia, 10),
        relief="solid",
        bd=1,
        highlightthickness=0,
        highlightbackground=BORDE,
        insertbackground=TEXTO,
    )
    if mostrar is not None:
        entrada.configure(show=mostrar)
    entrada.pack(fill="x", ipady=6, pady=(0, 14))


class ModaLogin(tk.Frame):
    """Formulario compacto de inicio de sesión con enlace a registro."""

    def __init__(self, padre, app):
        super().__init__(padre, bg=TARJETA)
        self.app = app
        self.familia = app.familia

        self.entrada_usuario = tk.Entry(self)
        _campo_form(
            self, self.familia, "Usuario (RUT) o correo", self.entrada_usuario
        )

        self.entrada_clave = tk.Entry(self)
        _campo_form(
            self, self.familia, "Contraseña", self.entrada_clave, mostrar="*"
        )

        self.mensaje = tk.Label(
            self,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
            wraplength=300,
            justify="left",
        )
        self.mensaje.pack(fill="x", pady=(0, 10))

        tk.Button(
            self,
            text="Iniciar sesión",
            command=self._iniciar_sesion,
            font=(self.familia, 10, "bold"),
            **_estilo_boton("primario"),
        ).pack(fill="x")

        fila = tk.Frame(self, bg=TARJETA)
        fila.pack(fill="x", pady=(14, 0))
        tk.Label(
            fila,
            text="¿No tienes cuenta?",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(side="left")
        tk.Button(
            fila,
            text="Registrarse",
            command=self._ir_registro,
            font=(self.familia, 9, "bold"),
            **_estilo_boton("enlace"),
        ).pack(side="left", padx=(6, 0))

        self.entrada_usuario.focus_set()
        self.bind("<Return>", lambda _e: self._iniciar_sesion())

    def _iniciar_sesion(self):
        try:
            usuario = self.entrada_usuario.get().strip()
            clave = self.entrada_clave.get()
            if not usuario:
                self.mensaje.configure(
                    text="Ingrese su RUT o correo.", fg=ERROR
                )
                return
            if not clave:
                self.mensaje.configure(
                    text="Ingrese su contraseña.", fg=ERROR
                )
                return
            if not existe_algun_cliente():
                self.mensaje.configure(
                    text="No hay cuentas registradas. Cree una cuenta primero.",
                    fg=ERROR,
                )
                return

            cliente = None
            rut_identificador = ""
            if "@" in usuario:
                correo_valido, mensaje_correo = validar_correo(usuario)
                if not correo_valido:
                    self.mensaje.configure(text=mensaje_correo, fg=ERROR)
                    return
                from app.datos import cliente_por_correo

                registrado = cliente_por_correo(correo_valido)
                if registrado is not None:
                    rut_identificador = registrado.rut_cliente
                    cliente = autenticar_cliente(
                        registrado.rut_cliente, clave
                    )
            else:
                rut_valido, mensaje_rut = validar_rut(usuario)
                if not rut_valido:
                    self.mensaje.configure(text=mensaje_rut, fg=ERROR)
                    return
                rut_identificador = rut_valido
                cliente = autenticar_cliente(rut_valido, clave)

            if cliente is None:
                bloqueo = obtener_mensaje_bloqueo(rut_identificador or usuario)
                self.mensaje.configure(
                    text=bloqueo
                    or "Credenciales inválidas o usuario deshabilitado.",
                    fg=ERROR,
                )
                return

            self.entrada_clave.delete(0, tk.END)
            self.app.sesion_iniciada(cliente)
        except Exception:
            self.mensaje.configure(
                text="No se pudo iniciar sesión. Intente nuevamente.",
                fg=ERROR,
            )

    def _ir_registro(self):
        self.app._abrir_modal("Crear cuenta", ModaRegistro, ancho=460)


class ModaRegistro(tk.Frame):
    """Formulario de registro de una cuenta nueva."""

    def __init__(self, padre, app):
        super().__init__(padre, bg=TARJETA)
        self.app = app
        self.familia = app.familia
        self.entradas = {}

        campos = [
            ("rut", "RUT (12.345.678-5)", None),
            ("nombre", "Nombre", None),
            ("apellido", "Apellido", None),
            ("correo", "Correo", None),
            ("fecha", "Fecha de nacimiento (dd/mm/yyyy)", None),
            ("clave", "Contraseña (mínimo 8 caracteres)", "*"),
        ]
        for clave, etiqueta, mostrar in campos:
            entrada = tk.Entry(self)
            _campo_form(self, self.familia, etiqueta, entrada, mostrar=mostrar)
            self.entradas[clave] = entrada

        self.mensaje = tk.Label(
            self,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
            wraplength=380,
            justify="left",
        )
        self.mensaje.pack(fill="x", pady=(0, 10))

        tk.Button(
            self,
            text="Crear cuenta",
            command=self._registrarse,
            font=(self.familia, 10, "bold"),
            **_estilo_boton("primario"),
        ).pack(fill="x")

        fila = tk.Frame(self, bg=TARJETA)
        fila.pack(fill="x", pady=(14, 0))
        tk.Label(
            fila,
            text="¿Ya tienes cuenta?",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(side="left")
        tk.Button(
            fila,
            text="Iniciar sesión",
            command=lambda: self.app.abrir_login(),
            font=(self.familia, 9, "bold"),
            **_estilo_boton("enlace"),
        ).pack(side="left", padx=(6, 0))

    def _registrarse(self):
        try:
            rut = self.entradas["rut"].get().strip()
            nombre = self.entradas["nombre"].get().strip()
            apellido = self.entradas["apellido"].get().strip()
            correo = self.entradas["correo"].get().strip()
            fecha = self.entradas["fecha"].get().strip()
            clave = self.entradas["clave"].get()

            rut_valido, mensaje = validar_rut(rut)
            if not rut_valido:
                self.mensaje.configure(text=mensaje, fg=ERROR)
                return
            if not nombre or not apellido:
                self.mensaje.configure(
                    text="Nombre y apellido son obligatorios.", fg=ERROR
                )
                return
            correo_valido, mensaje = validar_correo(correo)
            if not correo_valido:
                self.mensaje.configure(text=mensaje, fg=ERROR)
                return
            fecha_valida, mensaje = validar_fecha_nacimiento(fecha)
            if not fecha_valida:
                self.mensaje.configure(text=mensaje, fg=ERROR)
                return
            clave_valida, mensaje = validar_contrasena(clave)
            if not clave_valida:
                self.mensaje.configure(text=mensaje, fg=ERROR)
                return

            cliente, mensaje_bd = _capturar(
                crear_cliente,
                rut_valido,
                nombre,
                apellido,
                correo_valido,
                fecha_valida,
                clave_valida,
            )
            if cliente is None:
                self.mensaje.configure(
                    text=mensaje_bd or "No se pudo crear la cuenta.", fg=ERROR
                )
                return

            self.mensaje.configure(
                text="Cuenta creada con éxito. Ya puede iniciar sesión.",
                fg=EXITO,
            )
            self.after(700, lambda: self.app.abrir_login())
        except Exception:
            self.mensaje.configure(
                text="No se pudo crear la cuenta. Intente nuevamente.",
                fg=ERROR,
            )


class _PanelBase(tk.Frame):
    """Base para las secciones de la ventana."""

    def __init__(self, padre, app):
        super().__init__(padre, bg=FONDO)
        self.app = app
        self.familia = app.familia

    def al_mostrar(self):
        pass

    def _encabezado(self, titulo, subtitulo=""):
        barra = tk.Frame(self, bg=FONDO)
        barra.pack(fill="x", padx=30, pady=(26, 10))

        izq = tk.Frame(barra, bg=FONDO)
        izq.pack(side="left", anchor="w")
        tk.Label(
            izq,
            text=titulo,
            bg=FONDO,
            fg=TEXTO,
            font=(self.familia, 20, "bold"),
        ).pack(anchor="w")
        if subtitulo:
            tk.Label(
                izq,
                text=subtitulo,
                bg=FONDO,
                fg=TEXTO_SUAVE,
                font=(self.familia, 10),
            ).pack(anchor="w", pady=(2, 0))
        self._barra_derecha = tk.Frame(barra, bg=FONDO)
        self._barra_derecha.pack(side="right", anchor="e")
        return barra

    def _tarjeta(self, padre=None, **kwargs):
        return tk.Frame(
            padre or self,
            bg=TARJETA,
            highlightbackground=BORDE,
            highlightthickness=1,
            **kwargs,
        )

    def _titulo_tarjeta(self, padre, texto, extra=None):
        fila = tk.Frame(padre, bg=TARJETA)
        fila.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(
            fila,
            text=texto,
            bg=TARJETA,
            fg=TEXTO,
            font=(self.familia, 12, "bold"),
        ).pack(side="left")
        if extra is not None:
            tk.Label(
                fila,
                text=extra,
                bg=TARJETA,
                fg=TEXTO_SUAVE,
                font=(self.familia, 9),
            ).pack(side="right")
        return fila

    def _barra_filtros(self, padre, opciones, variable, al_cambiar):
        """Combo sobrio de filtro (estilo toolbar del mockup)."""
        contenedor = tk.Frame(padre, bg=TARJETA)
        contenedor.pack(fill="x", padx=16, pady=(0, 6))
        tk.Label(
            contenedor,
            text="Filtrar",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(side="left", padx=(0, 8))
        combo = ttk.Combobox(
            contenedor,
            values=opciones,
            textvariable=variable,
            state="readonly",
            width=24,
            font=(self.familia, 10),
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda _e: al_cambiar())
        return combo

    def _mensaje(self, padre, texto="", color=None):
        lbl = tk.Label(
            padre,
            text=texto,
            bg=TARJETA,
            fg=color or TEXTO_SUAVE,
            font=(self.familia, 9),
            justify="left",
        )
        return lbl

    def _mostrar_mensaje(self, lbl, texto, tipo="info"):
        colores = {"info": TEXTO_SUAVE, "exito": EXITO, "error": ERROR}
        lbl.configure(text=texto, fg=colores.get(tipo, TEXTO_SUAVE))


class PantallaAcceso(_PanelBase):
    """Portada de acceso: tarjeta central compacta con login y registro."""

    def __init__(self, padre, app):
        super().__init__(padre, app)

        centro = tk.Frame(self, bg=FONDO)
        centro.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            centro,
            text="WellnessTech",
            bg=FONDO,
            fg=TEXTO,
            font=(self.familia, 26, "bold"),
        ).pack()
        tk.Label(
            centro,
            text="Seguimiento de hábitos de salud, estudio, productividad y bienestar",
            bg=FONDO,
            fg=TEXTO_SUAVE,
            font=(self.familia, 10),
        ).pack(pady=(4, 24))

        tarjeta = self._tarjeta(centro, width=420, height=300)
        tarjeta.pack()
        tarjeta.pack_propagate(False)

        tk.Label(
            tarjeta,
            text="Bienvenido/a",
            bg=TARJETA,
            fg=TEXTO,
            font=(self.familia, 15, "bold"),
        ).pack(anchor="w", padx=28, pady=(24, 6))
        tk.Label(
            tarjeta,
            text=(
                "Inicie sesión para ver su avance, sus hábitos y sus rachas. "
                "Si aún no tiene cuenta, puede registrarse."
            ),
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
            wraplength=350,
            justify="left",
        ).pack(anchor="w", padx=28)

        tk.Button(
            tarjeta,
            text="Iniciar sesión",
            command=self.app.abrir_login,
            font=(self.familia, 10, "bold"),
            **_estilo_boton("primario"),
        ).pack(fill="x", padx=28, pady=(22, 8))

        tk.Button(
            tarjeta,
            text="Registrarse (crear cuenta)",
            command=lambda: self.app._abrir_modal(
                "Crear cuenta", ModaRegistro, ancho=460
            ),
            font=(self.familia, 10, "bold"),
            **_estilo_boton("secundario"),
        ).pack(fill="x", padx=28)

        self._nota = tk.Label(
            tarjeta,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        )
        self._nota.pack(anchor="w", padx=28, pady=(10, 0))

    def al_mostrar(self):
        self._nota.configure(text="")
        try:
            if not existe_algun_cliente():
                self._nota.configure(
                    text="Aún no hay cuentas registradas. Cree la primera.",
                    fg=TEXTO_SUAVE,
                )
        except Exception:
            pass


class PantallaHoy(_PanelBase):
    """Vista 'Hoy': KPIs, mensaje motivacional y hábitos del día con filtro."""

    def __init__(self, padre, app):
        super().__init__(padre, app)
        self._filtro = None
        self._datos_habitos = []

        self._encabezado(
            "Vista Hoy",
            "Avance del día y hábitos programados.",
        )

        self._lbl_fecha = tk.Label(
            self._barra_derecha,
            text="",
            bg=FONDO,
            fg=TEXTO_SUAVE,
            font=(self.familia, 10),
        )
        self._lbl_fecha.pack(anchor="e")

        kpis = tk.Frame(self, bg=FONDO)
        kpis.pack(fill="x", padx=30, pady=(4, 10))

        self._kpi_avance = self._tarjeta(kpis, width=260, height=112)
        self._kpi_avance.pack(side="left")
        self._kpi_avance.pack_propagate(False)
        self._construir_kpi(self._kpi_avance, "Avance diario")
        self._lbl_avance = self._kpi_valor(self._kpi_avance, "0%", color=ACENTO_OSCURO)
        self._lbl_conteo = self._kpi_nota(self._kpi_avance, "0/0 hábitos")

        self._kpi_completados = self._tarjeta(kpis, width=260, height=112)
        self._kpi_completados.pack(side="left", padx=(16, 0))
        self._kpi_completados.pack_propagate(False)
        self._construir_kpi(self._kpi_completados, "Completados hoy")
        self._lbl_completados = self._kpi_valor(self._kpi_completados, "0", color=EXITO)
        self._kpi_nota(self._kpi_completados, "hábitos cumplidos")

        self._kpi_pendientes = self._tarjeta(kpis, width=260, height=112)
        self._kpi_pendientes.pack(side="left", padx=(16, 0))
        self._kpi_pendientes.pack_propagate(False)
        self._construir_kpi(self._kpi_pendientes, "Pendientes hoy")
        self._lbl_pendientes = self._kpi_valor(self._kpi_pendientes, "0", color=AMBAR)
        self._kpi_nota(self._kpi_pendientes, "por completar")

        self._lbl_mensaje = tk.Label(
            kpis,
            text="",
            bg=TARJETA,
            fg=TEXTO,
            font=(self.familia, 10, "italic"),
            wraplength=300,
            justify="left",
            anchor="w",
            padx=16,
            pady=14,
            highlightbackground=BORDE,
            highlightthickness=1,
        )
        self._lbl_mensaje.pack(
            side="left", padx=(16, 0), fill="both", expand=True, ipady=8, pady=4
        )

        tarjeta = self._tarjeta(self)
        tarjeta.pack(fill="both", expand=True, padx=30, pady=(0, 26))
        self._titulo_tarjeta(tarjeta, "Hábitos de hoy")
        from tkinter import StringVar

        self._var_filtro = StringVar(value="Todos")
        self._barra_filtros(
            tarjeta,
            ["Todos", "Pendientes", "Completados"],
            self._var_filtro,
            self._aplicar_filtro,
        )

        contenedor = tk.Frame(tarjeta, bg=TARJETA)
        contenedor.pack(fill="both", expand=True)
        self._tabla_arbol = _crear_tabla(
            contenedor,
            [
                ("nombre", "HÁBITO", 320, "w"),
                ("categoria", "CATEGORÍA", 170, "w"),
                ("meta", "META", 110, "center"),
                ("estado", "ESTADO HOY", 140, "center"),
            ],
        )
        self._tabla_arbol.bind("<<TreeviewSelect>>", lambda _e: None)

        self._lbl_vacio = tk.Label(
            tarjeta,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        )

    # -- Helpers de KPI -----------------------------------------------------
    def _construir_kpi(self, padre, texto):
        tk.Label(
            padre,
            text=texto.upper(),
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 8, "bold"),
        ).pack(anchor="w", padx=18, pady=(14, 0))

    def _kpi_valor(self, padre, texto, color=TEXTO):
        lbl = tk.Label(
            padre,
            text=texto,
            bg=TARJETA,
            fg=color,
            font=(self.familia, 24, "bold"),
        )
        lbl.pack(anchor="w", padx=18)
        return lbl

    def _kpi_nota(self, padre, texto):
        lbl = tk.Label(
            padre,
            text=texto,
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        )
        lbl.pack(anchor="w", padx=18)
        return lbl

    def al_mostrar(self):
        try:
            vista = obtener_vista_hoy(self.app.cliente_actual)
            self._lbl_fecha.configure(text=f"Fecha: {vista['fecha']}")
            self._lbl_avance.configure(text=f"{vista['porcentaje']}%")
            self._lbl_conteo.configure(
                text=f"{vista['completados']}/{vista['total_programados']} hábitos"
            )
            self._lbl_completados.configure(text=str(vista["completados"]))
            pendientes = vista["total_programados"] - vista["completados"]
            self._lbl_pendientes.configure(text=str(pendientes))

            if vista["total_programados"] == 0:
                mensaje = "Hoy es un buen momento para registrar tu primer paso."
            elif vista["porcentaje"] >= 100:
                mensaje = "¡Buen trabajo! Completaste todos tus hábitos de hoy."
            elif vista["porcentaje"] >= 50:
                mensaje = "¡Vas muy bien! Te queda poco para cerrar el día."
            else:
                mensaje = "Sigue así: registra tus hábitos pendientes de hoy."
            self._lbl_mensaje.configure(text=mensaje)

            self._datos_habitos = vista["habitos"]
            self._aplicar_filtro()
        except Exception:
            self._lbl_mensaje.configure(
                text="No se pudo cargar la vista de hoy. Intente nuevamente."
            )

    def _aplicar_filtro(self):
        filtro = self._var_filtro.get()
        datos = self._datos_habitos
        if filtro == "Pendientes":
            datos = [h for h in datos if not h["cumplido"]]
        elif filtro == "Completados":
            datos = [h for h in datos if h["cumplido"]]

        filas = [
            (
                h["nombre"],
                h["categoria"].title(),
                h["meta"],
                "✓ Completado" if h["cumplido"] else "• Pendiente",
            )
            for h in datos
        ]
        if not filas:
            _llenar_tabla(
                self._tabla_arbol,
                [],
                texto_vacio=(
                    "Sin hábitos registrados."
                    if not self._datos_habitos
                    else "No hay hábitos con este filtro."
                ),
            )
            return
        _llenar_tabla(self._tabla_arbol, filas)


class PantallaHabitos(_PanelBase):
    """Gestión de hábitos: crear (modal), listar con filtros y cumplimiento."""

    def __init__(self, padre, app):
        super().__init__(padre, app)
        self._habitos = []

        self._encabezado(
            "Hábitos",
            "Cree, filtre y administre sus hábitos personales.",
        )
        tk.Button(
            self._barra_derecha,
            text="+ Nuevo hábito",
            command=self._abrir_modal_crear,
            font=(self.familia, 10, "bold"),
            **_estilo_boton("primario"),
        ).pack(anchor="e")

        # Tabla principal con filtros
        tarjeta = self._tarjeta(self)
        tarjeta.pack(fill="both", expand=True, padx=30, pady=(4, 12))

        self._titulo_tarjeta(tarjeta, "Mis hábitos")

        filtros = tk.Frame(tarjeta, bg=TARJETA)
        filtros.pack(fill="x", padx=16, pady=(0, 6))

        from tkinter import StringVar

        tk.Label(
            filtros,
            text="Categoría",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(side="left", padx=(0, 6))
        self._var_categoria = StringVar(value="Todas")
        combo_cat = ttk.Combobox(
            filtros,
            values=["Todas", *CATEGORIAS_HABITO],
            textvariable=self._var_categoria,
            state="readonly",
            width=16,
            font=(self.familia, 10),
        )
        combo_cat.pack(side="left", padx=(0, 16))
        combo_cat.bind("<<ComboboxSelected>>", lambda _e: self._aplicar_filtros())

        tk.Label(
            filtros,
            text="Estado",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(side="left", padx=(0, 6))
        self._var_estado = StringVar(value="Todos")
        combo_estado = ttk.Combobox(
            filtros,
            values=["Todos", "activo", "pausado", "archivado"],
            textvariable=self._var_estado,
            state="readonly",
            width=14,
            font=(self.familia, 10),
        )
        combo_estado.pack(side="left")
        combo_estado.bind("<<ComboboxSelected>>", lambda _e: self._aplicar_filtros())

        contenedor = tk.Frame(tarjeta, bg=TARJETA)
        contenedor.pack(fill="both", expand=True)
        self._arbol_habitos = _crear_tabla(
            contenedor,
            [
                ("id", "ID", 50, "center"),
                ("nombre", "HÁBITO", 220, "w"),
                ("categoria", "CATEGORÍA", 120, "w"),
                ("frecuencia", "FRECUENCIA", 120, "w"),
                ("meta", "META", 80, "center"),
                ("estado", "ESTADO", 100, "center"),
            ],
            alto=7,
        )
        self._arbol_habitos.bind(
            "<<TreeviewSelect>>", lambda _e: self._habilitar_acciones()
        )

        # Acciones sobre el hábito seleccionado
        acciones = tk.Frame(tarjeta, bg=TARJETA)
        acciones.pack(fill="x", padx=16, pady=(0, 12))

        self._botones_accion = []
        for texto, comando, variante in [
            ("Pausar", lambda: self._cambiar_estado("pausado"), "secundario"),
            ("Activar", lambda: self._cambiar_estado("activo"), "secundario"),
            ("Archivar", lambda: self._cambiar_estado("archivado"), "secundario"),
            ("Eliminar", self._eliminar_habito, "peligro"),
        ]:
            boton = tk.Button(
                acciones,
                text=texto,
                command=comando,
                font=(self.familia, 9, "bold"),
                state="disabled",
                **_estilo_boton(variante),
            )
            boton.pack(side="left", padx=(0, 8))
            self._botones_accion.append(boton)

        self._mensaje_accion = self._mensaje(acciones)
        self._mensaje_accion.pack(side="left", padx=(8, 0))

        # Panel de cumplimiento
        tarjeta_cumplimiento = self._tarjeta(self)
        tarjeta_cumplimiento.pack(fill="x", padx=30, pady=(0, 24))
        self._titulo_tarjeta(
            tarjeta_cumplimiento,
            "Registrar cumplimiento",
            extra="Hoy o fecha retroactiva (últimos 7 días)",
        )

        cuerpo = tk.Frame(tarjeta_cumplimiento, bg=TARJETA)
        cuerpo.pack(fill="x", padx=16, pady=(0, 14))

        self._entrada_fecha_cumplimiento = self._campo_inline(
            cuerpo, "Fecha (YYYY-MM-DD)", date.today().isoformat(), 16
        )
        self._entrada_cantidad = self._campo_inline(cuerpo, "Cantidad", "1", 10)
        self._entrada_observacion = self._campo_inline(
            cuerpo, "Observación (opcional)", "", 32
        )

        botones = tk.Frame(cuerpo, bg=TARJETA)
        botones.pack(side="left", padx=(8, 0), anchor="s")
        tk.Button(
            botones,
            text="Registrar",
            command=self._registrar_cumplimiento,
            font=(self.familia, 9, "bold"),
            state="disabled",
            **_estilo_boton("primario"),
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            botones,
            text="Quitar",
            command=self._quitar_cumplimiento,
            font=(self.familia, 9, "bold"),
            state="disabled",
            **_estilo_boton("secundario"),
        ).pack(side="left")

        self._btn_registrar_cumplimiento = botones.winfo_children()[0]
        self._btn_quitar_cumplimiento = botones.winfo_children()[1]

        self._mensaje_cumplimiento = tk.Label(
            tarjeta_cumplimiento,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        )
        self._mensaje_cumplimiento.pack(anchor="w", padx=16, pady=(0, 10))

    def _campo_inline(self, padre, etiqueta, valor, ancho):
        bloque = tk.Frame(padre, bg=TARJETA)
        bloque.pack(side="left", padx=(0, 14), anchor="s")
        tk.Label(
            bloque,
            text=etiqueta,
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(anchor="w", pady=(0, 3))
        entrada = tk.Entry(
            bloque,
            font=(self.familia, 10),
            width=ancho,
            relief="solid",
            bd=1,
            highlightthickness=0,
            highlightbackground=BORDE,
        )
        if valor:
            entrada.insert(0, valor)
        entrada.pack(ipady=4)
        return entrada

    # -- Datos --------------------------------------------------------------
    def al_mostrar(self):
        self._cargar_habitos()

    def _cargar_habitos(self):
        try:
            self._habitos = listar_habitos(self.app.cliente_actual)
            self._aplicar_filtros()
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_accion,
                "No se pudieron cargar los hábitos.",
                "error",
            )

    def _aplicar_filtros(self):
        categoria = self._var_categoria.get()
        estado = self._var_estado.get()

        filtrados = []
        for habito in self._habitos:
            if categoria != "Todas" and habito.categoria != categoria:
                continue
            if estado != "Todos" and habito.estado != estado:
                continue
            filtrados.append(habito)

        filas = [
            {
                "iid": str(h.id_habito),
                "values": (
                    h.id_habito,
                    h.nombre,
                    h.categoria.title(),
                    h.frecuencia,
                    h.meta,
                    _estado_habito_colores(h.estado)[0],
                ),
            }
            for h in filtrados
        ]
        if not filas:
            _llenar_tabla(
                self._arbol_habitos,
                [],
                texto_vacio=(
                    "Sin hábitos registrados. Cree uno con '+ Nuevo hábito'."
                    if not self._habitos
                    else "No hay hábitos con los filtros seleccionados."
                ),
            )
        else:
            _llenar_tabla(self._arbol_habitos, filas)
        self._habilitar_acciones()

    def _habilitar_acciones(self):
        hay_seleccion = bool(self._arbol_habitos.selection())
        estado = "normal" if hay_seleccion else "disabled"
        for boton in self._botones_accion:
            boton.configure(state=estado)
        self._btn_registrar_cumplimiento.configure(state=estado)
        self._btn_quitar_cumplimiento.configure(state=estado)

    def _habito_seleccionado(self):
        seleccion = self._arbol_habitos.selection()
        if not seleccion:
            messagebox.showinfo(
                "Selección requerida",
                "Seleccione un hábito de la tabla.",
                parent=self.app,
            )
            return None
        try:
            id_habito = int(seleccion[0])
        except ValueError:
            return None
        habito = obtener_habito(id_habito)
        if (
            habito is None
            or habito.cliente_habito != self.app.cliente_actual.id_cliente
        ):
            messagebox.showwarning(
                "Hábito no encontrado",
                "El hábito seleccionado no pertenece a su sesión.",
                parent=self.app,
            )
            return None
        return habito

    # -- Modal de creación --------------------------------------------------
    def _abrir_modal_crear(self):
        self.app._abrir_modal(
            "Nuevo hábito",
            ModaCrearHabito,
            ancho=440,
            al_crear=self._cargar_habitos,
        )

    # -- Acciones -----------------------------------------------------------
    def _cambiar_estado(self, nuevo_estado):
        habito = self._habito_seleccionado()
        if habito is None:
            return
        try:
            resultado, mensaje = _capturar(
                cambiar_estado_habito, habito, nuevo_estado
            )
            if resultado is None:
                self._mostrar_mensaje(
                    self._mensaje_accion,
                    mensaje or "No se pudo cambiar el estado.",
                    "error",
                )
                return
            self._mostrar_mensaje(
                self._mensaje_accion,
                f"Estado actualizado a '{resultado.estado}'.",
                "exito",
            )
            self._cargar_habitos()
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_accion,
                "No se pudo cambiar el estado.",
                "error",
            )

    def _eliminar_habito(self):
        habito = self._habito_seleccionado()
        if habito is None:
            return
        confirmar = messagebox.askyesno(
            "Eliminar hábito",
            f"¿Confirma eliminar (baja lógica) el hábito '{habito.nombre}'?",
            parent=self.app,
        )
        if not confirmar:
            return
        try:
            resultado, mensaje = _capturar(eliminar_habito, habito)
            if resultado is None:
                self._mostrar_mensaje(
                    self._mensaje_accion,
                    mensaje or "No se pudo eliminar el hábito.",
                    "error",
                )
                return
            self._mostrar_mensaje(
                self._mensaje_accion,
                f"Hábito '{habito.nombre}' eliminado.",
                "exito",
            )
            self._cargar_habitos()
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_accion,
                "No se pudo eliminar el hábito.",
                "error",
            )

    def _registrar_cumplimiento(self):
        habito = self._habito_seleccionado()
        if habito is None:
            return
        try:
            fecha_texto = self._entrada_fecha_cumplimiento.get().strip()
            try:
                fecha = date.fromisoformat(fecha_texto)
            except ValueError:
                self._mostrar_mensaje(
                    self._mensaje_cumplimiento,
                    "Fecha inválida. Use el formato YYYY-MM-DD.",
                    "error",
                )
                return
            cantidad = self._entrada_cantidad.get().strip() or "1"
            observacion = self._entrada_observacion.get().strip()
            registro, mensaje = _capturar(
                registrar_cumplimiento, habito, fecha, cantidad, observacion
            )
            if registro is None:
                self._mostrar_mensaje(
                    self._mensaje_cumplimiento,
                    mensaje or "No se pudo registrar el cumplimiento.",
                    "error",
                )
                return
            self._mostrar_mensaje(
                self._mensaje_cumplimiento,
                mensaje or "Cumplimiento registrado.",
                "exito",
            )
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_cumplimiento,
                "No se pudo registrar el cumplimiento.",
                "error",
            )

    def _quitar_cumplimiento(self):
        habito = self._habito_seleccionado()
        if habito is None:
            return
        try:
            fecha_texto = self._entrada_fecha_cumplimiento.get().strip()
            try:
                fecha = date.fromisoformat(fecha_texto)
            except ValueError:
                self._mostrar_mensaje(
                    self._mensaje_cumplimiento,
                    "Fecha inválida. Use el formato YYYY-MM-DD.",
                    "error",
                )
                return
            _, mensaje = _capturar(quitar_cumplimiento, habito, fecha)
            self._mostrar_mensaje(
                self._mensaje_cumplimiento,
                mensaje or "Operación finalizada.",
                "exito",
            )
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_cumplimiento,
                "No se pudo quitar el cumplimiento.",
                "error",
            )


class ModaCrearHabito(tk.Frame):
    """Contenido del modal para crear un hábito."""

    def __init__(self, padre, app, al_crear=None):
        super().__init__(padre, bg=TARJETA)
        self.app = app
        self.familia = app.familia
        self.al_crear = al_crear
        self.entradas = {}

        entrada_nombre = tk.Entry(self)
        _campo_form(self, self.familia, "Nombre del hábito", entrada_nombre)
        self.entradas["nombre"] = entrada_nombre

        fila = tk.Frame(self, bg=TARJETA)
        fila.pack(fill="x", pady=(0, 14))

        izq = tk.Frame(fila, bg=TARJETA)
        izq.pack(side="left", fill="x", expand=True)
        tk.Label(
            izq,
            text="Categoría",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(anchor="w", pady=(0, 4))
        from tkinter import StringVar

        self.var_categoria = StringVar(value=CATEGORIAS_HABITO[0])
        ttk.Combobox(
            izq,
            values=list(CATEGORIAS_HABITO),
            textvariable=self.var_categoria,
            state="readonly",
            font=(self.familia, 10),
        ).pack(fill="x")

        der = tk.Frame(fila, bg=TARJETA)
        der.pack(side="left", fill="x", expand=True, padx=(12, 0))
        tk.Label(
            der,
            text="Frecuencia",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(anchor="w", pady=(0, 4))
        self.var_frecuencia = StringVar(value=FRECUENCIAS_HABITO[0])
        ttk.Combobox(
            der,
            values=list(FRECUENCIAS_HABITO),
            textvariable=self.var_frecuencia,
            state="readonly",
            font=(self.familia, 10),
        ).pack(fill="x")

        fila2 = tk.Frame(self, bg=TARJETA)
        fila2.pack(fill="x", pady=(0, 14))

        izq2 = tk.Frame(fila2, bg=TARJETA)
        izq2.pack(side="left", fill="x", expand=True)
        tk.Label(
            izq2,
            text="Meta (número positivo)",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(anchor="w", pady=(0, 4))
        self.entradas["meta"] = tk.Entry(
            izq2,
            font=(self.familia, 10),
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.entradas["meta"].pack(fill="x", ipady=5)

        der2 = tk.Frame(fila2, bg=TARJETA)
        der2.pack(side="left", fill="x", expand=True, padx=(12, 0))
        tk.Label(
            der2,
            text="Unidad (opcional)",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        ).pack(anchor="w", pady=(0, 4))
        self.entradas["unidad"] = tk.Entry(
            der2,
            font=(self.familia, 10),
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.entradas["unidad"].pack(fill="x", ipady=5)

        entrada_dias = tk.Entry(self)
        _campo_form(
            self,
            self.familia,
            "Días específicos (solo si frecuencia = dias_especificos, ej: lun,mie,vie)",
            entrada_dias,
        )
        self.entradas["dias"] = entrada_dias

        self.mensaje = tk.Label(
            self,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
            wraplength=380,
            justify="left",
        )
        self.mensaje.pack(fill="x", pady=(0, 10))

        botones = tk.Frame(self, bg=TARJETA)
        botones.pack(fill="x")
        tk.Button(
            botones,
            text="Crear hábito",
            command=self._crear,
            font=(self.familia, 10, "bold"),
            **_estilo_boton("primario"),
        ).pack(side="left")
        tk.Button(
            botones,
            text="Cancelar",
            command=lambda: self.app._cerrar_modal(),
            font=(self.familia, 10),
            **_estilo_boton("secundario"),
        ).pack(side="left", padx=(8, 0))

    def _crear(self):
        try:
            nombre = self.entradas["nombre"].get().strip()
            categoria = self.var_categoria.get()
            frecuencia = self.var_frecuencia.get()
            meta = self.entradas["meta"].get().strip()
            unidad = self.entradas["unidad"].get().strip()
            dias = self.entradas["dias"].get().strip()

            habito, mensaje = _capturar(
                crear_habito,
                self.app.cliente_actual,
                nombre,
                categoria,
                frecuencia,
                meta,
                unidad=unidad,
                dias_especificos=dias,
            )
            if habito is None:
                self.mensaje.configure(
                    text=mensaje or "No se pudo crear el hábito.", fg=ERROR
                )
                return
            self.app._cerrar_modal()
            if callable(self.al_crear):
                self.al_crear()
            messagebox.showinfo(
                "Hábito creado",
                f"Hábito '{habito.nombre}' creado con éxito.",
                parent=self.app,
            )
        except Exception:
            self.mensaje.configure(
                text="No se pudo crear el hábito. Intente nuevamente.", fg=ERROR
            )


class PantallaSeguimiento(_PanelBase):
    """Rachas, logros/hitos y resumen semanal."""

    def __init__(self, padre, app):
        super().__init__(padre, app)
        self._filas_rachas = []

        self._encabezado(
            "Seguimiento y resúmenes",
            "Rachas, logros e hitos de sus hábitos.",
        )

        tarjeta_rachas = self._tarjeta(self)
        tarjeta_rachas.pack(fill="both", expand=True, padx=30, pady=(4, 12))
        self._titulo_tarjeta(tarjeta_rachas, "Rachas y logros por hábito")

        from tkinter import StringVar

        self._var_filtro = StringVar(value="Todos")
        self._barra_filtros(
            tarjeta_rachas,
            ["Todos", "Con racha activa", "Con logros"],
            self._var_filtro,
            self._aplicar_filtro,
        )

        contenedor = tk.Frame(tarjeta_rachas, bg=TARJETA)
        contenedor.pack(fill="both", expand=True)
        self._arbol_rachas = _crear_tabla(
            contenedor,
            [
                ("nombre", "HÁBITO", 230, "w"),
                ("racha_actual", "RACHA ACTUAL", 110, "center"),
                ("mejor_racha", "MEJOR RACHA", 110, "center"),
                ("logros", "LOGROS", 180, "w"),
                ("mensaje", "MENSAJE", 420, "w"),
            ],
            alto=7,
        )

        tarjeta_resumen = self._tarjeta(self)
        tarjeta_resumen.pack(fill="x", padx=30, pady=(0, 24))
        self._titulo_tarjeta(tarjeta_resumen, "Resumen semanal")

        self._lbl_resumen = tk.Label(
            tarjeta_resumen,
            text="",
            bg=TARJETA,
            fg=TEXTO,
            font=(self.familia, 10),
            justify="left",
            anchor="w",
            padx=16,
            pady=10,
        )
        self._lbl_resumen.pack(fill="x")

    def al_mostrar(self):
        try:
            habitos = listar_habitos(self.app.cliente_actual)
            self._filas_rachas = []
            for habito in habitos:
                resumen = obtener_resumen_habito(habito)
                self._filas_rachas.append(
                    {
                        "nombre": habito.nombre,
                        "racha_actual": resumen["racha_actual"],
                        "mejor_racha": resumen["mejor_racha"],
                        "logros": resumen["logros"],
                        "mensaje": resumen["mensaje"],
                    }
                )
            self._aplicar_filtro()
        except Exception:
            _llenar_tabla(
                self._arbol_rachas, [], texto_vacio="No se pudieron cargar las rachas."
            )

        try:
            resumen = obtener_resumen_semanal_cliente(self.app.cliente_actual)
            lineas = [f"Periodo analizado: {resumen['periodo']}"]
            if not resumen["estadisticas"]:
                lineas.append("No hay datos suficientes para generar el resumen.")
            else:
                lineas.append("Cumplimiento semanal por hábito:")
                for item in resumen["estadisticas"]:
                    lineas.append(f"   • {item['nombre']}: {item['porcentaje']}%")
                logros = resumen["resumen"]["logros"]
                lineas.append(
                    "Logros: " + (", ".join(logros) if logros else "ninguno")
                )
                lineas.append(
                    "Hábito de menor cumplimiento: "
                    + str(resumen["resumen"]["habito_menor_cumplimiento"])
                )
                lineas.append("Sugerencia: " + resumen["resumen"]["sugerencia"])
            self._lbl_resumen.configure(text="\n".join(lineas))
        except Exception:
            self._lbl_resumen.configure(
                text="No se pudo generar el resumen semanal."
            )

    def _aplicar_filtro(self):
        filtro = self._var_filtro.get()
        datos = self._filas_rachas
        if filtro == "Con racha activa":
            datos = [d for d in datos if d["racha_actual"] > 0]
        elif filtro == "Con logros":
            datos = [d for d in datos if d["logros"]]

        filas = [
            (
                d["nombre"],
                d["racha_actual"],
                d["mejor_racha"],
                ", ".join(f"{h} días" for h in d["logros"]) or "-",
                d["mensaje"],
            )
            for d in datos
        ]
        if not filas:
            _llenar_tabla(
                self._arbol_rachas,
                [],
                texto_vacio=(
                    "Sin hábitos registrados. Cree un hábito para ver sus rachas."
                    if not self._filas_rachas
                    else "No hay hábitos con este filtro."
                ),
            )
            return
        _llenar_tabla(self._arbol_rachas, filas)


class PantallaAdministracion(_PanelBase):
    """Panel de administración (exclusivo del rol Administrador).

    Permite consultar cuentas y habilitarlas/deshabilitarlas. Todas las
    acciones pasan por la capa de negocio (con validación de rol) y quedan
    registradas en la auditoría (OWASP A09).
    """

    def __init__(self, padre, app):
        super().__init__(padre, app)
        self._usuarios = []

        self._encabezado(
            "Administración",
            "Consulta y estado de las cuentas registradas (solo Administrador).",
        )

        self._lbl_permiso = tk.Label(
            self._barra_derecha,
            text="",
            bg=FONDO,
            fg=ERROR,
            font=(self.familia, 10, "bold"),
        )
        self._lbl_permiso.pack(anchor="e")

        tarjeta = self._tarjeta(self)
        tarjeta.pack(fill="both", expand=True, padx=30, pady=(4, 12))
        self._titulo_tarjeta(tarjeta, "Cuentas registradas")
        self._lbl_total = tk.Label(
            tarjeta,
            text="",
            bg=TARJETA,
            fg=TEXTO_SUAVE,
            font=(self.familia, 9),
        )
        self._lbl_total.pack(anchor="w", padx=16)

        from tkinter import StringVar

        self._var_filtro = StringVar(value="Todas")
        self._barra_filtros(
            tarjeta,
            ["Todas", "Habilitadas", "Deshabilitadas", "Administradores"],
            self._var_filtro,
            self._aplicar_filtro,
        )

        contenedor = tk.Frame(tarjeta, bg=TARJETA)
        contenedor.pack(fill="both", expand=True)
        self._arbol_usuarios = _crear_tabla(
            contenedor,
            [
                ("id", "ID", 56, "center"),
                ("rut", "RUT", 140, "w"),
                ("nombre", "NOMBRE COMPLETO", 250, "w"),
                ("correo", "CORREO", 260, "w"),
                ("estado", "ESTADO", 120, "center"),
                ("rol", "ROL", 120, "center"),
            ],
            alto=8,
        )
        self._arbol_usuarios.bind(
            "<<TreeviewSelect>>", lambda _e: self._habilitar_acciones()
        )

        acciones = tk.Frame(tarjeta, bg=TARJETA)
        acciones.pack(fill="x", padx=16, pady=(0, 12))

        self._botones_estado = []
        for texto, comando, variante in [
            ("Habilitar cuenta", lambda: self._cambiar_estado(True), "primario"),
            ("Deshabilitar cuenta", lambda: self._cambiar_estado(False), "peligro"),
        ]:
            boton = tk.Button(
                acciones,
                text=texto,
                command=comando,
                font=(self.familia, 9, "bold"),
                state="disabled",
                **_estilo_boton(variante),
            )
            boton.pack(side="left", padx=(0, 8))
            self._botones_estado.append(boton)

        self._mensaje_admin = self._mensaje(acciones)
        self._mensaje_admin.pack(side="left", padx=(8, 0))

        # Registro reciente de auditoría
        tarjeta_auditoria = self._tarjeta(self)
        tarjeta_auditoria.pack(fill="x", padx=30, pady=(0, 20))
        self._titulo_tarjeta(
            tarjeta_auditoria,
            "Auditoría administrativa reciente",
            extra="Solo acciones del administrador",
        )
        contenedor_auditoria = tk.Frame(tarjeta_auditoria, bg=TARJETA)
        contenedor_auditoria.pack(fill="x")
        self._arbol_auditoria = _crear_tabla(
            contenedor_auditoria,
            [
                ("fecha", "FECHA/HORA", 160, "w"),
                ("rut", "ADMIN (RUT)", 130, "w"),
                ("accion", "ACCIÓN", 200, "w"),
                ("detalle", "DETALLE", 460, "w"),
            ],
            alto=4,
        )

        self._habilitar_acciones()

    def al_mostrar(self):
        if not self.app.es_admin():
            self._lbl_permiso.configure(
                text="Sección disponible solo para el rol Administrador."
            )
            self._lbl_total.configure(text="")
            _llenar_tabla(
                self._arbol_usuarios,
                [],
                texto_vacio="No tiene permisos para ver esta sección.",
            )
            _llenar_tabla(self._arbol_auditoria, [])
            self._habilitar_acciones()
            return

        self._lbl_permiso.configure(text="")
        try:
            usuarios = listar_usuarios_admin(self.app.cliente_actual)
            self._usuarios = []
            for usuario in usuarios:
                self._usuarios.append(
                    {
                        "id": usuario.id_cliente,
                        "rut": usuario.rut_cliente,
                        "nombre": f"{usuario.nombre_cliente} {usuario.apellido_cliente}",
                        "correo": usuario.correo_cliente,
                        "habilitado": bool(usuario.cliente_habilitado),
                        "es_admin": es_administrador(usuario.rut_cliente),
                    }
                )
            self._lbl_total.configure(
                text=f"Total de cuentas registradas: {len(self._usuarios)}"
            )
            self._aplicar_filtro()
            self._cargar_auditoria()
        except PermissionError:
            self._lbl_permiso.configure(
                text="Sección disponible solo para el rol Administrador."
            )
        except Exception:
            self._usuarios = []
            _llenar_tabla(
                self._arbol_usuarios,
                [],
                texto_vacio="No se pudo cargar la lista de usuarios.",
            )
        self._habilitar_acciones()

    def _cargar_auditoria(self):
        try:
            eventos = listar_auditoria(limite=50)
            filas = [
                (
                    evento.fecha_hora.strftime("%Y-%m-%d %H:%M:%S")
                    if evento.fecha_hora
                    else "-",
                    evento.rut_administrador,
                    evento.accion,
                    evento.detalle or "-",
                )
                for evento in eventos
            ]
            if not filas:
                _llenar_tabla(
                    self._arbol_auditoria,
                    [],
                    texto_vacio="Sin eventos de auditoría registrados.",
                )
                return
            _llenar_tabla(self._arbol_auditoria, filas)
        except Exception:
            _llenar_tabla(self._arbol_auditoria, [])

    def _aplicar_filtro(self):
        if not self.app.es_admin():
            return
        filtro = self._var_filtro.get()
        datos = self._usuarios
        if filtro == "Habilitadas":
            datos = [u for u in datos if u["habilitado"]]
        elif filtro == "Deshabilitadas":
            datos = [u for u in datos if not u["habilitado"]]
        elif filtro == "Administradores":
            datos = [u for u in datos if u["es_admin"]]

        filas = [
            {
                "iid": str(u["id"]),
                "values": (
                    u["id"],
                    u["rut"],
                    u["nombre"],
                    u["correo"],
                    "Habilitado" if u["habilitado"] else "Deshabilitado",
                    "Administrador" if u["es_admin"] else "Usuario",
                ),
            }
            for u in datos
        ]
        if not filas:
            _llenar_tabla(
                self._arbol_usuarios,
                [],
                texto_vacio=(
                    "Sin usuarios registrados."
                    if not self._usuarios
                    else "No hay usuarios con este filtro."
                ),
            )
            return
        _llenar_tabla(self._arbol_usuarios, filas)

    def _habilitar_acciones(self):
        permitido = self.app.es_admin() and bool(self._arbol_usuarios.selection())
        estado = "normal" if permitido else "disabled"
        for boton in self._botones_estado:
            boton.configure(state=estado)

    def _cambiar_estado(self, habilitado: bool):
        if not self.app.es_admin():
            messagebox.showinfo(
                "Acceso restringido",
                "Solo un administrador puede modificar cuentas.",
                parent=self.app,
            )
            return

        seleccion = self._arbol_usuarios.selection()
        if not seleccion:
            messagebox.showinfo(
                "Selección requerida",
                "Seleccione una cuenta de la tabla.",
                parent=self.app,
            )
            return
        try:
            id_usuario = int(seleccion[0])
        except ValueError:
            return

        objetivo = next(
            (u for u in self._usuarios if u["id"] == id_usuario), None
        )
        if objetivo is None:
            return

        if not habilitado and objetivo["rut"] == self.app.cliente_actual.rut_cliente:
            messagebox.showwarning(
                "Acción no permitida",
                "No puede deshabilitar su propia cuenta de administrador.",
                parent=self.app,
            )
            return

        accion_txt = "habilitar" if habilitado else "deshabilitar"
        if not messagebox.askyesno(
            "Confirmar acción",
            f"¿Confirma {accion_txt} la cuenta de {objetivo['nombre']} "
            f"({objetivo['rut']})?",
            parent=self.app,
        ):
            return

        try:
            resultado, mensaje = _capturar(
                cambiar_estado_cuenta,
                self.app.cliente_actual,
                objetivo["rut"],
                habilitado,
            )
            if resultado is None:
                self._mostrar_mensaje(
                    self._mensaje_admin,
                    mensaje or "No se pudo cambiar el estado de la cuenta.",
                    "error",
                )
                return
            self._mostrar_mensaje(
                self._mensaje_admin,
                mensaje or "Estado de la cuenta actualizado.",
                "exito",
            )
            self.al_mostrar()
        except PermissionError:
            self._mostrar_mensaje(
                self._mensaje_admin,
                "No tiene permisos para esta acción.",
                "error",
            )
        except Exception:
            self._mostrar_mensaje(
                self._mensaje_admin,
                "No se pudo cambiar el estado de la cuenta.",
                "error",
            )


def iniciar_aplicacion():
    """Punto de entrada de la interfaz gráfica."""
    inicializar_base_datos()
    app = AplicacionWellnessTech()
    app.mainloop()


if __name__ == "__main__":
    iniciar_aplicacion()
