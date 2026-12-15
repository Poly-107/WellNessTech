from datetime import date, timedelta
import unittest

from app.negocio.nego_habito import (
    calcular_avance_diario,
    calcular_avance_meta_objetivo,
    calcular_porcentaje_cumplimiento,
    calcular_rachas,
    es_fecha_retroactiva_valida,
    generar_resumen_semanal,
    obtener_logros_racha,
    obtener_mensaje_motivacional,
    puede_cambiar_estado_habito,
)


class TestRachasWellnessTech(unittest.TestCase):

    def test_sin_cumplimientos_retorna_ceros(self):
        resultado = calcular_rachas([], fecha_referencia=date(2026, 11, 24))
        self.assertEqual(resultado, {"racha_actual": 0, "mejor_racha": 0})

    def test_dias_consecutivos_hasta_referencia(self):
        fechas = [
            date(2026, 11, 22),
            date(2026, 11, 23),
            date(2026, 11, 24),
        ]
        resultado = calcular_rachas(
            fechas, fecha_referencia=date(2026, 11, 24)
        )
        self.assertEqual(resultado, {"racha_actual": 3, "mejor_racha": 3})

    def test_mejor_racha_mayor_que_racha_actual_tras_corte(self):
        fechas = [
            "2026-11-01",
            "2026-11-02",
            "2026-11-03",
            "2026-11-04",
            "2026-11-23",
        ]
        resultado = calcular_rachas(
            fechas, fecha_referencia=date(2026, 11, 24)
        )
        self.assertEqual(resultado, {"racha_actual": 1, "mejor_racha": 4})

    def test_fechas_duplicadas_y_desordenadas_no_alteran_conteo(self):
        fechas = [
            date(2026, 11, 24),
            date(2026, 11, 22),
            date(2026, 11, 23),
            date(2026, 11, 23),
        ]
        resultado = calcular_rachas(
            fechas, fecha_referencia=date(2026, 11, 24)
        )
        self.assertEqual(resultado, {"racha_actual": 3, "mejor_racha": 3})

    def test_racha_cortada_hace_varios_dias(self):
        fechas = [date(2026, 11, 10), date(2026, 11, 11)]
        resultado = calcular_rachas(
            fechas, fecha_referencia=date(2026, 11, 24)
        )
        self.assertEqual(resultado, {"racha_actual": 0, "mejor_racha": 2})


class TestEstadisticasYLogrosWellnessTech(unittest.TestCase):

    def test_avance_diario_casos_clave(self):
        self.assertEqual(calcular_avance_diario(0, 4), 0.0)
        self.assertEqual(calcular_avance_diario(2, 4), 50.0)
        self.assertEqual(calcular_avance_diario(4, 4), 100.0)
        self.assertEqual(calcular_avance_diario(3, 0), 0.0)

    def test_porcentaje_cumplimiento_semanal_o_categoria(self):
        self.assertEqual(calcular_porcentaje_cumplimiento(5, 7), 71.43)
        self.assertEqual(calcular_porcentaje_cumplimiento(7, 7), 100.0)
        self.assertEqual(calcular_porcentaje_cumplimiento(2, 0), 0.0)

    def test_logros_por_hitos_de_racha(self):
        self.assertEqual(obtener_logros_racha(0), [])
        self.assertEqual(obtener_logros_racha(7), [7])
        self.assertEqual(obtener_logros_racha(30), [7, 30])
        self.assertEqual(obtener_logros_racha(100), [7, 30, 100])


class TestRegistroRetroactivoWellnessTech(unittest.TestCase):

    def test_fecha_dentro_de_ultimos_7_dias_es_valida(self):
        ref = date(2026, 11, 24)
        for dias_atras in (0, 1, 3, 7):
            with self.subTest(dias_atras=dias_atras):
                fecha = ref - timedelta(days=dias_atras)
                valida, _ = es_fecha_retroactiva_valida(
                    fecha, fecha_referencia=ref
                )
                self.assertTrue(valida)

    def test_fecha_futura_es_rechazada(self):
        ref = date(2026, 11, 24)
        valida, mensaje = es_fecha_retroactiva_valida(
            date(2026, 11, 25), fecha_referencia=ref
        )
        self.assertFalse(valida)
        self.assertIn("futuras", mensaje)

    def test_fecha_mas_antigua_que_7_dias_es_rechazada(self):
        ref = date(2026, 11, 24)
        valida, _ = es_fecha_retroactiva_valida(
            date(2026, 11, 16), fecha_referencia=ref
        )
        self.assertFalse(valida)


class TestMetasYEstadosHabitoWellnessTech(unittest.TestCase):

    def test_avance_meta_objetivo_y_dias_restantes(self):
        resultado = calcular_avance_meta_objetivo(
            acumulado=15,
            meta_objetivo=30,
            fecha_objetivo=date(2026, 12, 4),
            fecha_actual=date(2026, 11, 24),
        )
        self.assertEqual(
            resultado,
            {
                "porcentaje_alcanzado": 50.0,
                "dias_restantes": 10,
                "vencida": False,
            },
        )

    def test_meta_vencida_sin_completar(self):
        resultado = calcular_avance_meta_objetivo(
            acumulado=8,
            meta_objetivo=20,
            fecha_objetivo=date(2026, 11, 20),
            fecha_actual=date(2026, 11, 24),
        )
        self.assertEqual(resultado["porcentaje_alcanzado"], 40.0)
        self.assertEqual(resultado["dias_restantes"], -4)
        self.assertTrue(resultado["vencida"])

    def test_transiciones_de_estado_habito(self):
        permitida, _ = puede_cambiar_estado_habito("activo", "pausado")
        self.assertTrue(permitida)

        bloqueada, _ = puede_cambiar_estado_habito("eliminado", "activo")
        self.assertFalse(bloqueada)


class TestMotivacionYResumenWellnessTech(unittest.TestCase):

    def test_mensajes_motivacionales_racha_y_recaida(self):
        mensaje_recaida = obtener_mensaje_motivacional(0, hubo_recaida=True)
        self.assertIn("oportunidad", mensaje_recaida)

        mensaje_racha = obtener_mensaje_motivacional(10)
        self.assertIn("10 días", mensaje_racha)

    def test_resumen_semanal_identifica_logros_y_menor_cumplimiento(self):
        datos = [
            {"nombre": "Beber agua", "porcentaje": 90.0},
            {"nombre": "Estudiar 1h", "porcentaje": 40.0},
        ]
        resumen = generar_resumen_semanal(datos)
        self.assertEqual(resumen["logros"], ["Beber agua"])
        self.assertEqual(resumen["habito_menor_cumplimiento"], "Estudiar 1h")
        self.assertIn("Estudiar 1h", resumen["sugerencia"])


if __name__ == "__main__":
    unittest.main()
