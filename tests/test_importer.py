import gc
import tempfile
import unittest
import uuid
from pathlib import Path

from openpyxl import Workbook

from db.repository import MatchRepository
from db.schema import init_db
from importers.excel_importer import importar_excel_partidos
from importers.normalizer import normalizar_fila_estadistica, parsear_porcentaje


class TestImporter(unittest.TestCase):
    def setUp(self) -> None:
        base_dir = Path(tempfile.gettempdir()) / "app_predicciones_tests"
        base_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = str(base_dir / f"test_{uuid.uuid4().hex}.db")
        self.xlsx_path = base_dir / f"plantilla_{uuid.uuid4().hex}.xlsx"
        init_db(self.db_path)
        self.addCleanup(self._cleanup)
        self.repo = MatchRepository(self.db_path)

    def _cleanup(self) -> None:
        gc.collect()
        for p in (
            Path(self.db_path),
            Path(f"{self.db_path}-wal"),
            Path(f"{self.db_path}-shm"),
            Path(f"{self.db_path}-journal"),
            self.xlsx_path,
        ):
            if p.exists():
                try:
                    p.unlink()
                except PermissionError:
                    pass

    def _crear_excel_ejemplo(self, linea_goles: float = 2.0) -> None:
        wb = Workbook()
        ws_p = wb.active
        ws_p.title = "partidos"
        ws_p.append(
            [
                "match_id",
                "fecha",
                "liga",
                "equipo_local",
                "equipo_visita",
                "h2h_vl",
                "h2h_e",
                "h2h_vv",
                "linea_goles",
                "linea_tiros_puerta",
                "linea_tarjetas",
            ]
        )
        ws_p.append(
            [
                "M001",
                "2026-12-28",
                "LaLiga",
                "Real Madrid",
                "Sevilla",
                5,
                2,
                1,
                linea_goles,
                8.5,
                4.5,
            ]
        )

        ws_e = wb.create_sheet("estadisticas")
        ws_e.append(
            [
                "match_id",
                "lado",
                "bloque",
                "pct_ganados",
                "goles_anotados",
                "goles_recibidos",
                "penales_anotados",
                "penales_intentados",
            ]
        )
        ws_e.append(["M001", "local", "todos", "(65.5%)", 1.8, 1.0, 2, 2])
        ws_e.append(["M001", "visita", "todos", "40%", 1.4, 1.2, 1, 2])
        wb.save(self.xlsx_path)
        wb.close()

    def test_parsear_porcentaje_entre_parentesis(self) -> None:
        self.assertEqual(parsear_porcentaje("(65.5%)"), 65.5)
        self.assertEqual(parsear_porcentaje("70%"), 70.0)
        self.assertIsNone(parsear_porcentaje("-"))

    def test_normalizar_estadistica_tipos(self) -> None:
        fila = normalizar_fila_estadistica(
            {
                "match_id": "M001",
                "lado": "LOCAL",
                "bloque": "TODOS",
                "pct_ganados": "(62%)",
                "penales_anotados": "3",
            }
        )
        self.assertEqual(fila["lado"], "local")
        self.assertEqual(fila["bloque"], "todos")
        self.assertEqual(fila["pct_ganados"], 62.0)
        self.assertEqual(fila["penales_anotados"], 3)

    def test_importa_y_recalcula_picks_pendientes(self) -> None:
        self._crear_excel_ejemplo(linea_goles=2.0)
        importar_excel_partidos(self.xlsx_path, self.repo, recalcular=False)

        pick_id = self.repo.crear_pick(
            {
                "match_id": "M001",
                "mercado": "goles",
                "seleccion": "alta",
                "linea": 2.0,
                "valor_proyectado": 2.7,
                "confianza": 0.85,
                "estado": "pendiente",
            }
        )

        # Reimportamos con línea movida a 3.5
        self._crear_excel_ejemplo(linea_goles=3.5)
        res = importar_excel_partidos(self.xlsx_path, self.repo, recalcular=True)

        self.assertEqual(res.partidos_importados, 1)
        self.assertEqual(res.estadisticas_importadas, 2)
        self.assertEqual(res.picks_recalculados, 1)
        self.assertEqual(res.errores, [])

        pick = self.repo.listar_picks_por_partido("M001")[0]
        self.assertEqual(pick["id"], pick_id)
        self.assertEqual(pick["linea"], 3.5)
        self.assertEqual(pick["seleccion"], "alta")
        self.assertLess(pick["confianza"], 0.85)


if __name__ == "__main__":
    unittest.main()