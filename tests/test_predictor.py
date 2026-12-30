import unittest

from domain.predictor import (
    calcular_confianza,
    calcular_valor_proyectado,
    recalcular_pick,
)


class TestPredictor(unittest.TestCase):
    def setUp(self) -> None:
        self.stats = [
            {
                "lado": "local",
                "bloque": "todos",
                "goles_anotados": 1.8,
                "goles_recibidos": 1.0,
                "remates_puerta": 5.2,
                "tarjetas": 2.1,
            },
            {
                "lado": "visita",
                "bloque": "todos",
                "goles_anotados": 1.4,
                "goles_recibidos": 1.2,
                "remates_puerta": 4.1,
                "tarjetas": 2.4,
            },
        ]

    def test_valor_proyectado_goles_cruce_ataque_defensa(self) -> None:
        # local: (1.8 + 1.2)/2 = 1.5; visita: (1.4 + 1.0)/2 = 1.2 -> 2.7
        proy = calcular_valor_proyectado("goles", self.stats)
        self.assertEqual(proy, 2.7)

    def test_valor_proyectado_tarjetas_suma_promedios(self) -> None:
        proy = calcular_valor_proyectado("tarjetas", self.stats)
        self.assertEqual(proy, 4.5)

    def test_confianza_baja_al_subir_linea_en_alta(self) -> None:
        conf_favorable = calcular_confianza("alta", 2.0, 2.7)
        conf_desfavorable = calcular_confianza("alta", 3.5, 2.7)
        self.assertGreater(conf_favorable, conf_desfavorable)

    def test_recalcular_pick_pendiente_mantiene_seleccion(self) -> None:
        pick = {
            "match_id": "M001",
            "mercado": "goles",
            "seleccion": "alta",
            "linea": 2.0,
            "valor_proyectado": 2.7,
            "confianza": 0.85,
            "estado": "pendiente",
        }
        partido = {"match_id": "M001", "linea_goles": 3.5}
        actualizado = recalcular_pick(pick, partido, self.stats)
        self.assertEqual(actualizado["seleccion"], "alta")
        self.assertEqual(actualizado["linea"], 3.5)
        self.assertLess(actualizado["confianza"], 0.85)

    def test_recalcular_pick_cerrado_no_se_modifica(self) -> None:
        pick = {
            "match_id": "M001",
            "mercado": "goles",
            "seleccion": "alta",
            "linea": 2.5,
            "valor_proyectado": 2.9,
            "confianza": 0.7,
            "estado": "W",
        }
        partido = {"match_id": "M001", "linea_goles": 4.5}
        actualizado = recalcular_pick(pick, partido, self.stats)
        self.assertEqual(actualizado, pick)

    def test_datos_incompletos_devuelve_none(self) -> None:
        self.assertIsNone(calcular_valor_proyectado("goles", []))


if __name__ == "__main__":
    unittest.main()