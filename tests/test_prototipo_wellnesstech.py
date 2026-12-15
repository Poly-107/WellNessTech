import os
import tempfile
import unittest
from datetime import date, timedelta

from app.auxiliares import validar_rut


class TestValidacionesPrototipo(unittest.TestCase):

    def test_rut_valido_se_normaliza(self):
        rut, mensaje = validar_rut("12.345.678-5")
        self.assertEqual(rut, "12.345.678-5")
        self.assertEqual(mensaje, "RUT válido.")

    def test_rut_digito_verificador_incorrecto(self):
        rut, _ = validar_rut("12.345.678-9")
        self.assertEqual(rut, "")

    def test_rut_formato_invalido(self):
        rut, _ = validar_rut("abc")
        self.assertEqual(rut, "")


class TestLogicaHabitosPrototipo(unittest.TestCase):

    def test_validar_rut_exportado_en_auxiliares(self):
        from app.auxiliares import validar_rut as rut_aux
        rut, _ = rut_aux("11.111.111-1")
        self.assertEqual(rut, "11.111.111-1")

    def test_hash_contrasena_no_guarda_texto_plano(self):
        from app.negocio.nego_cliente import hash_contrasena, verificar_contrasena
        cifrado = hash_contrasena("ClaveSegura1")
        self.assertNotIn("ClaveSegura1", cifrado)
        self.assertTrue(verificar_contrasena("ClaveSegura1", cifrado))
        self.assertFalse(verificar_contrasena("OtraClave", cifrado))


if __name__ == "__main__":
    unittest.main()
