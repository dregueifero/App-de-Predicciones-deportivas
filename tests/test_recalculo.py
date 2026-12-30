import contextlib
import gc
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from db.repository import MatchRepository
from db.schema import init_db
from domain.recalculo import recalcular_picks_partido


class TestRecalculo(unittest.TestCase):
    def setUp(self) -> None:
        base_dir = Path(tempfile.gettempdir()) / "app_predicciones_tests"
        base_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = str(base_dir / f"test_{uuid.uuid4().hex}.db")
        init_db(self.db_path)
        self.addCleanup(self._cleanup_db)
        self.repo = MatchRepository(self.db_path)

        self.partido = {
            "match_id": "M001",
            "fecha": "2026-12-27",
            "liga": "LaLiga",
            "equipo_local": "Real Madrid",
            "equipo_visita": "Sevilla",
            "linea_goles": 2.0,
        }
        self.repo.upsert_partido(self.partido)
        self.repo.upsert_estadistica(
            {
                "match_id": "M001",
                "lado": "local",
                "bloque": "todos",
                "goles_anotados": 1.8,
                "goles_recibidos": 1.0,
            }
        )
        self.repo.upsert_estadistica(
            {
                "match_id": "M001",
                "lado": "visita",
                "bloque": "todos",
                "goles_anotados": 1.4,
                "goles_recibidos": 1.2,
            }
        )

    def _cleanup_db(self) -> None:
        gc.collect()
        path = Path(self.db_path)
        for suffix in ("", "-wal", "-shm", "-journal"):
            archivo = Path(f"{path}{suffix}")
            if archivo.exists():
                try:
                    archivo.unlink()
                except PermissionError:
                    pass

    def test_recalcula_pick_pendiente_al_cambiar_linea(self) -> None:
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
        self.repo.upsert_partido({**self.partido, "linea_goles": 3.5})

        actualizados = recalcular_picks_partido(self.repo, "M001")
        self.assertEqual(len(actualizados), 1)

        picks = {p["id"]: p for p in self.repo.listar_picks_por_partido("M001")}
        self.assertEqual(picks[pick_id]["linea"], 3.5)
        self.assertEqual(picks[pick_id]["valor_proyectado"], 2.7)
        self.assertLess(picks[pick_id]["confianza"], 0.85)
        self.assertEqual(picks[pick_id]["seleccion"], "alta")

    def test_no_toca_picks_cerrados(self) -> None:
        pick_cerrado = self.repo.crear_pick(
            {
                "match_id": "M001",
                "mercado": "goles",
                "seleccion": "alta",
                "linea": 2.0,
                "valor_proyectado": 2.7,
                "confianza": 0.85,
                "estado": "W",
            }
        )
        self.repo.upsert_partido({**self.partido, "linea_goles": 4.0})

        actualizados = recalcular_picks_partido(self.repo, "M001")
        self.assertEqual(actualizados, [])

        pick_db = self.repo.listar_picks_por_partido("M001")[0]
        self.assertEqual(pick_db["id"], pick_cerrado)
        self.assertEqual(pick_db["linea"], 2.0)
        self.assertEqual(pick_db["confianza"], 0.85)

    def test_partido_inexistente_retorna_vacio(self) -> None:
        self.assertEqual(recalcular_picks_partido(self.repo, "NO_EXISTE"), [])


if __name__ == "__main__":
    unittest.main()