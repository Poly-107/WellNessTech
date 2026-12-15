import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from app.presentacion.menu import menu_acceso


class TestMenuAcceso(unittest.TestCase):

    def _capturar(self, entradas, cliente_retorno=None):
        salida = StringIO()
        with patch("builtins.input", side_effect=entradas), patch(
            "app.presentacion.menu.iniciar_sesion",
            return_value=cliente_retorno,
        ), redirect_stdout(salida):
            resultado = menu_acceso()
        return resultado, salida.getvalue()

    def test_opcion_salir_retorna_none(self):
        resultado, salida = self._capturar(["0"])
        self.assertIsNone(resultado)
        self.assertIn("1. Iniciar sesión", salida)
        self.assertIn("2. Registrarse (crear cuenta)", salida)
        self.assertIn("0. Salir", salida)

    def test_opcion_invalida_y_reintento_hasta_salir(self):
        resultado, salida = self._capturar(["9", "0"])
        self.assertIsNone(resultado)
        self.assertIn("Opción inválida.", salida)

    def test_inicio_sesion_fallido_vuelve_al_menu_de_acceso(self):
        resultado, salida = self._capturar(["1", "0"], cliente_retorno=None)
        self.assertIsNone(resultado)
        self.assertEqual(salida.count("=== WELLNESSTECH - ACCESO ==="), 2)

    def test_inicio_sesion_exitoso_devuelve_cliente(self):
        cliente = object()
        with patch(
            "app.presentacion.menu.existe_algun_cliente", return_value=True
        ):
            resultado, _ = self._capturar(["1"], cliente_retorno=cliente)
        self.assertIs(resultado, cliente)

    def test_registrarse_invoca_flujo_y_vuelve_al_menu(self):
        salida = StringIO()
        with patch("builtins.input", side_effect=["2", "0"]), patch(
            "app.presentacion.menu.ingresar_cliente",
            return_value=object(),
        ) as mock_registro, redirect_stdout(salida):
            resultado = menu_acceso()
        self.assertIsNone(resultado)
        mock_registro.assert_called_once()
        self.assertIn("Cuenta creada", salida.getvalue())

    def test_base_vacia_muestra_mensaje_claro_y_no_llama_login(self):
        salida = StringIO()
        with patch("builtins.input", side_effect=["1", "0"]), patch(
            "app.presentacion.menu.existe_algun_cliente", return_value=False
        ), patch("app.presentacion.menu.iniciar_sesion") as mock_login, redirect_stdout(
            salida
        ):
            resultado = menu_acceso()
        self.assertIsNone(resultado)
        mock_login.assert_not_called()
        self.assertIn("No hay cuentas registradas", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
