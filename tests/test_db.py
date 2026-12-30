import contextlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from db.schema import init_db

INSERT_PARTIDO = """
    INSERT INTO partidos (match_id, fecha, liga, equipo_local, equipo_visita)
    VALUES ('M001', '2026-12-27', 'LaLiga', 'Real Madrid', 'Sevilla')
"""


class TestSchema(unittest.TestCase):
    def setUp(self) -> None:
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.db_path = str(Path(tmpdir.name) / "test.db")
        init_db(self.db_path)

        self.conn = sqlite3.connect(self.db_path)
        # Las limpiezas van en orden inverso: primero cierra, luego borra
        self.addCleanup(self.conn.close)
        self.conn.execute("PRAGMA foreign_keys = ON;")

    def _ejecutar(self, sql: str) -> None:
        with self.conn:
            self.conn.execute(sql)

    def test_tablas_creadas(self) -> None:
        filas = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
        tablas = {fila[0] for fila in filas}
        self.assertTrue({"partidos", "estadisticas", "picks"}.issubset(tablas))

    def test_rechaza_mercado_invalido(self) -> None:
        self._ejecutar(INSERT_PARTIDO)
        with self.assertRaises(sqlite3.IntegrityError):
            self._ejecutar("""
                INSERT INTO picks (match_id, mercado, seleccion, linea)
                VALUES ('M001', 'corners', 'alta', 9.5)
            """)

    def test_rechaza_estadistica_duplicada(self) -> None:
        self._ejecutar(INSERT_PARTIDO)
        sql = """
            INSERT INTO estadisticas (match_id, lado, bloque, goles_anotados)
            VALUES ('M001', 'local', 'todos', 2.1)
        """
        self._ejecutar(sql)
        with self.assertRaises(sqlite3.IntegrityError):
            self._ejecutar(sql)

    def test_borrado_en_cascada(self) -> None:
        self._ejecutar(INSERT_PARTIDO)
        self._ejecutar("""
            INSERT INTO picks (match_id, mercado, seleccion, linea)
            VALUES ('M001', 'goles', 'alta', 2.5)
        """)
        self._ejecutar("DELETE FROM partidos WHERE match_id = 'M001'")
        restantes = self.conn.execute(
            "SELECT COUNT(*) FROM picks WHERE match_id = 'M001'"
        ).fetchone()[0]
        self.assertEqual(restantes, 0)


if __name__ == "__main__":
    unittest.main()