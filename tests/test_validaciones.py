from decimal import Decimal
import unittest

from app.auxiliares.validaciones import (
    validar_categoria_habito,
    validar_contrasena,
    validar_correo,
    validar_frecuencia_habito,
    validar_meta_habito,
)


class TestValidacionesWellnessTech(unittest.TestCase):

    def test_validar_correo_valido_y_limpio(self):
        correo, mensaje = validar_correo("  Usuario@WellnessTech.CL  ")
        self.assertEqual(correo, "usuario@wellnesstech.cl")
        self.assertEqual(mensaje, "Formato de correo correcto")

    def test_validar_correo_invalido(self):
        correo, mensaje = validar_correo("correo-sin-arroba")
        self.assertEqual(correo, "")
        self.assertEqual(mensaje, "Formato de correo incorrecto")

    def test_validar_contrasena_minimo_ocho_caracteres(self):
        valida, _ = validar_contrasena("Habitos2026!")
        self.assertEqual(valida, "Habitos2026!")

        corta, _ = validar_contrasena("1234567")
        self.assertIsNone(corta)

    def test_validar_categoria_habito(self):
        cat, _ = validar_categoria_habito("Salud")
        self.assertEqual(cat, "salud")

        invalida, _ = validar_categoria_habito("deportes_extremos")
        self.assertIsNone(invalida)

    def test_validar_frecuencia_habito(self):
        freq, _ = validar_frecuencia_habito("diaria")
        self.assertEqual(freq, "diaria")

        invalida, _ = validar_frecuencia_habito("cada_dos_anos")
        self.assertIsNone(invalida)

    def test_validar_meta_habito(self):
        meta, _ = validar_meta_habito("30")
        self.assertEqual(meta, Decimal("30"))

        cero, _ = validar_meta_habito("0")
        self.assertIsNone(cero)

        negativa, _ = validar_meta_habito("-5")
        self.assertIsNone(negativa)


if __name__ == "__main__":
    unittest.main()
    