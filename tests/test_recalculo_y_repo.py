import sqlite3
import tempfile
import unittest
from pathlib import Path

from db.repository import MatchRepository
from domain.recalculo import recalcular_picks_partido
from ui.state import AppState


SCHEMA_SQL = """
CREATE TABLE partidos (
    match_id TEXT PRIMARY KEY,
    fecha TEXT,
    liga TEXT,
    equipo_local TEXT,
    equipo_visita TEXT,
    h2h_vl INTEGER DEFAULT 0,
    h2h_e INTEGER DEFAULT 0,
    h2h_vv INTEGER DEFAULT 0,
    linea_goles REAL,
    linea_tiros_puerta REAL,
    linea_tarjetas REAL
);

CREATE TABLE estadisticas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    lado TEXT NOT NULL,
    bloque TEXT NOT NULL,
    pct_ganados REAL,
    pct_ambos_marcan REAL,
    pct_mas_2_5 REAL,
    pct_marco_primero REAL,
    pct_recibio_primero REAL,
    pct_gana_empata REAL,
    pct_ganador_1h REAL,
    pct_valla_invicta REAL,
    goles_anotados REAL,
    goles_recibidos REAL,
    xg REAL,
    xga REAL,
    remates REAL,
    remates_puerta REAL,
    corners REAL,
    tarjetas REAL,
    penales_anotados REAL,
    penales_intentados REAL,
    UNIQUE(match_id, lado, bloque)
);

CREATE TABLE picks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    mercado TEXT NOT NULL,
    seleccion TEXT NOT NULL,
    linea REAL NOT NULL,
    valor_proyectado REAL,
    confianza REAL,
    estado TEXT DEFAULT 'pendiente'
);
"""


class TestRecalculoYRepo(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp_dir.name) / "test_predicciones.db")
        conn = sqlite3.connect(self.db_path)
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        conn.close()

        self.repo = MatchRepository(self.db_path)
        self.repo.upsert_partido(
            {
                "match_id": "M001",
                "fecha": "2026-12-30",
                "liga": "Premier League",
                "equipo_local": "Local A",
                "equipo_visita": "Visita A",
                "linea_goles": 2.5,
                "linea_tiros_puerta": 6.0,
                "linea_tarjetas": 4.5,
            }
        )
        self.repo.upsert_partido(
            {
                "match_id": "M002",
                "fecha": "2026-12-31",
                "liga": "Premier League",
                "equipo_local": "Local B",
                "equipo_visita": "Visita B",
                "linea_goles": 2.5,
                "linea_tiros_puerta": 6.0,
                "linea_tarjetas": 4.5,
            }
        )
        self.repo.upsert_estadistica(
            {
                "match_id": "M001",
                "lado": "local",
                "bloque": "general",
                "goles_anotados": 1.6,
                "goles_recibidos": 1.2,
                "remates_puerta": 5.5,
                "tarjetas": 2.2,
            }
        )
        self.repo.upsert_estadistica(
            {
                "match_id": "M001",
                "lado": "visita",
                "bloque": "general",
                "goles_anotados": 1.4,
                "goles_recibidos": 1.1,
                "remates_puerta": 5.0,
                "tarjetas": 2.0,
            }
        )

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_listar_todos_los_picks_y_state_global(self) -> None:
        p1 = self.repo.crear_pick(
            {
                "match_id": "M001",
                "mercado": "goles",
                "seleccion": "alta",
                "linea": 2.5,
                "valor_proyectado": 2.9,
                "confianza": 0.65,
                "estado": "W",
            }
        )
        self.repo.crear_pick(
            {
                "match_id": "M002",
                "mercado": "goles",
                "seleccion": "baja",
                "linea": 2.5,
                "valor_proyectado": 2.1,
                "confianza": 0.60,
                "estado": "pendiente",
            }
        )

        todos = self.repo.listar_todos_los_picks()
        self.assertEqual(len(todos), 2)

        state = AppState(repo=self.repo)
        state.cargar_partidos()
        state.seleccionar_partido("M001")
        self.assertEqual(len(state.picks_actuales), 1)
        self.assertEqual(len(state.obtener_picks_globales()), 2)

        state.cambiar_estado_pick(p1, "M001", "L")
        actualizados = {p["id"]: p["estado"] for p in state.obtener_picks_globales()}
        self.assertEqual(actualizados[p1], "L")

    def test_recalcular_respeta_resueltos_y_persiste_seleccion_en_pendientes(self) -> None:
        pick_resuelto_id = self.repo.crear_pick(
            {
                "match_id": "M001",
                "mercado": "tarjetas",
                "seleccion": "alta",
                "linea": 4.5,
                "valor_proyectado": 4.2,
                "confianza": 0.55,
                "estado": "W",
            }
        )
        pick_pendiente_id = self.repo.crear_pick(
            {
                "match_id": "M001",
                "mercado": "goles",
                "seleccion": "alta",
                "linea": 2.5,
                "valor_proyectado": 3.0,
                "confianza": 0.70,
                "estado": "pendiente",
            }
        )

        partido = self.repo.obtener_partido("M001")
        assert partido is not None
        partido["linea_goles"] = 4.5
        self.repo.upsert_partido(partido)

        recalcular_picks_partido(self.repo, "M001")
        picks = {p["id"]: p for p in self.repo.listar_picks_por_partido("M001")}

        # El pick resuelto no debe alterarse
        self.assertEqual(picks[pick_resuelto_id]["estado"], "W")
        self.assertEqual(picks[pick_resuelto_id]["linea"], 4.5)
        self.assertEqual(picks[pick_resuelto_id]["seleccion"], "alta")

        # El pick pendiente debe reflejar la nueva línea
        self.assertEqual(picks[pick_pendiente_id]["estado"], "pendiente")
        self.assertEqual(picks[pick_pendiente_id]["linea"], 4.5)


if __name__ == "__main__":
    unittest.main()
    