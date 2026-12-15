"""Pruebas de las medidas OWASP A07 (bloqueo de acceso) y A09 (auditoría).

Cada clase de prueba usa una base SQLite temporal aislada para no tocar la base
real del proyecto ni interferir con el resto de las pruebas.
"""
import os
import shutil
import tempfile
import unittest


class _BaseBDTemporal(unittest.TestCase):
    """Aísla la base de datos en un archivo SQLite temporal por clase."""

    @classmethod
    def setUpClass(cls):
        from peewee import SqliteDatabase

        from app.datos import conexion

        cls._database_original = conexion.base_datos().obj
        cls._tmpdir = tempfile.mkdtemp(prefix="wt_seguridad_")
        ruta = os.path.join(cls._tmpdir, "test_seguridad.db")

        # Apunta el proxy global a un SQLite temporal con tablas nuevas.
        conexion.database.initialize(
            SqliteDatabase(ruta, pragmas={"foreign_keys": 1})
        )
        from app.datos.inicializar import inicializar_base_datos

        inicializar_base_datos()

    @classmethod
    def tearDownClass(cls):
        from app.datos import conexion

        try:
            conexion.database.obj.close()
        except Exception:
            pass
        if cls._database_original is not None:
            conexion.database.initialize(cls._database_original)
        shutil.rmtree(cls._tmpdir, ignore_errors=True)

    def setUp(self):
        from app.negocio import seguridad_acceso

        seguridad_acceso.reiniciar_estado_acceso()


class TestBloqueoIntentosFallidos(_BaseBDTemporal):
    """OWASP A07 - Bloqueo tras 5 intentos fallidos consecutivos."""

    CLAVE = "ClaveDePrueba1"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from app.negocio.nego_cliente import crear_cliente

        cls.cliente = crear_cliente(
            "12.345.678-5",
            "Ana",
            "Lopez",
            "ana.seguridad@ejemplo.com",
            "15/03/2000",
            cls.CLAVE,
        )
        assert cls.cliente is not None

    def test_cinco_intentos_fallidos_bloquean_la_cuenta(self):
        from app.negocio import (
            autenticar_cliente,
            esta_bloqueado,
            obtener_mensaje_bloqueo,
            seguridad_acceso,
        )

        rut = "12.345.678-5"
        for intento in range(seguridad_acceso.MAX_INTENTOS_FALLIDOS):
            self.assertIsNone(autenticar_cliente(rut, "ClaveIncorrecta1"))

        bloqueado, restante, mensaje = esta_bloqueado(rut)
        self.assertTrue(bloqueado)
        self.assertGreater(restante, 0)
        self.assertIn("bloqueado", mensaje.lower())
        self.assertIn("min", mensaje)

        # Aun con la clave correcta, no puede entrar mientras está bloqueado.
        self.assertIsNone(autenticar_cliente(rut, self.CLAVE))

    def test_mensaje_de_bloqueo_controlado(self):
        from app.negocio import autenticar_cliente, obtener_mensaje_bloqueo

        rut = "12.345.678-5"
        for _ in range(5):
            autenticar_cliente(rut, "MalaClave999")
        mensaje = obtener_mensaje_bloqueo(rut)
        self.assertIn("Acceso bloqueado temporalmente", mensaje)
        self.assertNotIn("Traceback", mensaje)
        self.assertNotIn("Error", mensaje)

    def test_login_exitoso_reinicia_el_contador(self):
        from app.negocio import (
            autenticar_cliente,
            esta_bloqueado,
            intentos_fallidos_restantes,
        )

        rut = "12.345.678-5"
        for _ in range(4):
            autenticar_cliente(rut, "MalaClave999")
        self.assertEqual(intentos_fallidos_restantes(rut), 1)

        cliente = autenticar_cliente(rut, self.CLAVE)
        self.assertIsNotNone(cliente)
        self.assertFalse(esta_bloqueado(rut)[0])
        self.assertEqual(intentos_fallidos_restantes(rut), 5)

    def test_no_bloquea_antes_de_cinco_intentos(self):
        from app.negocio import esta_bloqueado, autenticar_cliente

        rut = "12.345.678-5"
        for _ in range(4):
            autenticar_cliente(rut, "MalaClave999")
        self.assertFalse(esta_bloqueado(rut)[0])
        self.assertIsNotNone(autenticar_cliente(rut, self.CLAVE))

    def test_bloqueo_por_identificador_normalizado(self):
        from app.negocio import autenticar_cliente, esta_bloqueado

        for _ in range(5):
            autenticar_cliente("12.345.678-5", "MalaClave999")
        # Con espacios / minúsculas sigue bloqueado el mismo identificador.
        self.assertTrue(esta_bloqueado(" 12.345.678-5 ")[0])
        self.assertIsNone(autenticar_cliente(" 12.345.678-5 ", self.CLAVE))


class TestAuditoriaAdministrador(_BaseBDTemporal):
    """OWASP A09 - Registro de auditoría de acciones administrativas."""

    CLAVE = "ClaveDePrueba1"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        os.environ["WELLNESSTECH_ADMIN_RUT"] = "11.111.111-1"
        from app.negocio.nego_cliente import crear_cliente

        cls.admin = crear_cliente(
            "11.111.111-1", "Admin", "Demo", "admin@ejemplo.com", "10/10/1985", cls.CLAVE
        )
        cls.usuario = crear_cliente(
            "22.222.222-2", "Bea", "Soto", "bea@ejemplo.com", "02/05/1998", cls.CLAVE
        )
        assert cls.admin is not None and cls.usuario is not None

    @classmethod
    def tearDownClass(cls):
        os.environ.pop("WELLNESSTECH_ADMIN_RUT", None)
        super().tearDownClass()

    def test_consulta_panel_admin_queda_auditada(self):
        from app.modelos.auditoria import AuditoriaAdmin
        from app.negocio import listar_auditoria, listar_usuarios_admin

        antes = AuditoriaAdmin.select().count()
        usuarios = listar_usuarios_admin(self.admin)
        self.assertGreaterEqual(len(usuarios), 2)

        eventos = listar_auditoria(limite=5)
        self.assertGreater(AuditoriaAdmin.select().count(), antes)
        reciente = eventos[0]
        self.assertEqual(reciente.rut_administrador, "11.111.111-1")
        self.assertEqual(reciente.accion, "CONSULTA_PANEL_ADMIN")
        self.assertIn("cuentas", reciente.detalle.lower())

    def test_cambio_estado_cuenta_queda_auditado(self):
        from app.datos import cliente_por_rut
        from app.negocio import cambiar_estado_cuenta, listar_auditoria

        resultado = cambiar_estado_cuenta(self.admin, "22.222.222-2", False)
        self.assertIsNotNone(resultado)
        self.assertFalse(cliente_por_rut("22.222.222-2").cliente_habilitado)

        evento = listar_auditoria(limite=1)[0]
        self.assertEqual(evento.accion, "CAMBIO_ESTADO_CUENTA")
        self.assertEqual(evento.rut_administrador, "11.111.111-1")
        self.assertIn("22.222.222-2", evento.detalle)
        self.assertIn("deshabilitada", evento.detalle.lower())

        # Restaura la cuenta
        cambiar_estado_cuenta(self.admin, "22.222.222-2", True)
        self.assertTrue(cliente_por_rut("22.222.222-2").cliente_habilitado)

    def test_usuario_normal_no_puede_ejecutar_acciones_admin(self):
        from app.negocio import cambiar_estado_cuenta, listar_usuarios_admin

        with self.assertRaises(PermissionError):
            listar_usuarios_admin(self.usuario)
        with self.assertRaises(PermissionError):
            cambiar_estado_cuenta(self.usuario, "11.111.111-1", False)

        from app.negocio import listar_auditoria

        evento = listar_auditoria(limite=1)[0]
        self.assertEqual(evento.accion, "ACCESO_DENEGADO")
        self.assertFalse(evento.exitoso)

    def test_auditoria_no_guarda_contrasenas(self):
        from app.negocio import listar_auditoria, listar_usuarios_admin

        listar_usuarios_admin(self.admin)
        for evento in listar_auditoria(limite=20):
            texto = f"{evento.accion} {evento.detalle}"
            self.assertNotIn(self.CLAVE, texto)
            self.assertNotIn("pbkdf2", texto)
            self.assertNotIn("contrasena", texto.lower())

    def test_escritura_de_log_de_auditoria(self):
        from app.negocio import listar_usuarios_admin
        from app.negocio.nego_auditoria import _ruta_log

        listar_usuarios_admin(self.admin)
        ruta = _ruta_log()
        self.assertTrue(ruta.exists())
        contenido = ruta.read_text(encoding="utf-8")
        self.assertIn("CONSULTA_PANEL_ADMIN", contenido)
        self.assertIn("11.111.111-1", contenido)


if __name__ == "__main__":
    unittest.main()
