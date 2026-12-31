import contextlib
import sqlite3
from typing import Any


class MatchRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def upsert_partido(self, partido: dict[str, Any]) -> None:
        sql = """
            INSERT INTO partidos (
                match_id, fecha, liga, equipo_local, equipo_visita,
                h2h_vl, h2h_e, h2h_vv,
                linea_goles, linea_tiros_puerta, linea_tarjetas
            )
            VALUES (
                :match_id, :fecha, :liga, :equipo_local, :equipo_visita,
                :h2h_vl, :h2h_e, :h2h_vv,
                :linea_goles, :linea_tiros_puerta, :linea_tarjetas
            )
            ON CONFLICT(match_id) DO UPDATE SET
                fecha = excluded.fecha,
                liga = excluded.liga,
                equipo_local = excluded.equipo_local,
                equipo_visita = excluded.equipo_visita,
                h2h_vl = excluded.h2h_vl,
                h2h_e = excluded.h2h_e,
                h2h_vv = excluded.h2h_vv,
                linea_goles = excluded.linea_goles,
                linea_tiros_puerta = excluded.linea_tiros_puerta,
                linea_tarjetas = excluded.linea_tarjetas
        """
        payload = {
            "h2h_vl": 0,
            "h2h_e": 0,
            "h2h_vv": 0,
            "linea_goles": None,
            "linea_tiros_puerta": None,
            "linea_tarjetas": None,
            **partido,
        }
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(sql, payload)

    def upsert_estadistica(self, estadistica: dict[str, Any]) -> None:
        columnas = [
            "match_id",
            "lado",
            "bloque",
            "pct_ganados",
            "pct_ambos_marcan",
            "pct_mas_2_5",
            "pct_marco_primero",
            "pct_recibio_primero",
            "pct_gana_empata",
            "pct_ganador_1h",
            "pct_valla_invicta",
            "goles_anotados",
            "goles_recibidos",
            "xg",
            "xga",
            "remates",
            "remates_puerta",
            "corners",
            "tarjetas",
            "penales_anotados",
            "penales_intentados",
        ]
        placeholders = ", ".join(f":{col}" for col in columnas)
        updates = ", ".join(
            f"{col} = excluded.{col}"
            for col in columnas
            if col not in ("match_id", "lado", "bloque")
        )
        sql = f"""
            INSERT INTO estadisticas ({", ".join(columnas)})
            VALUES ({placeholders})
            ON CONFLICT(match_id, lado, bloque) DO UPDATE SET
                {updates}
        """
        payload = {col: None for col in columnas}
        payload.update(estadistica)
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(sql, payload)

    def crear_pick(self, pick: dict[str, Any]) -> int:
        sql = """
            INSERT INTO picks (
                match_id, mercado, seleccion, linea,
                valor_proyectado, confianza, estado
            )
            VALUES (
                :match_id, :mercado, :seleccion, :linea,
                :valor_proyectado, :confianza, :estado
            )
        """
        payload = {
            "valor_proyectado": None,
            "confianza": None,
            "estado": "pendiente",
            **pick,
        }
        with contextlib.closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(sql, payload)
                return int(cursor.lastrowid)

    def obtener_partido(self, match_id: str) -> dict[str, Any] | None:
        with contextlib.closing(self._connect()) as conn:
            fila = conn.execute(
                "SELECT * FROM partidos WHERE match_id = ?",
                (match_id,),
            ).fetchone()
        return dict(fila) if fila is not None else None

    def listar_partidos(self) -> list[dict[str, Any]]:
        with contextlib.closing(self._connect()) as conn:
            filas = conn.execute(
                "SELECT * FROM partidos ORDER BY fecha ASC, match_id ASC"
            ).fetchall()
        return [dict(fila) for fila in filas]

    def listar_picks_por_partido(self, match_id: str) -> list[dict[str, Any]]:
        with contextlib.closing(self._connect()) as conn:
            filas = conn.execute(
                "SELECT * FROM picks WHERE match_id = ? ORDER BY id ASC",
                (match_id,),
            ).fetchall()
        return [dict(fila) for fila in filas]

    def listar_todos_los_picks(self) -> list[dict[str, Any]]:
        with contextlib.closing(self._connect()) as conn:
            filas = conn.execute(
                "SELECT * FROM picks ORDER BY match_id ASC, id ASC"
            ).fetchall()
        return [dict(fila) for fila in filas]

    def actualizar_pick_proyeccion(
        self,
        pick_id: int,
        linea: float,
        valor_proyectado: float | None,
        confianza: float | None,
    ) -> None:
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    UPDATE picks
                    SET linea = ?, valor_proyectado = ?, confianza = ?
                    WHERE id = ?
                    """,
                    (linea, valor_proyectado, confianza, pick_id),
                )

    def actualizar_pick_recalculado(
        self,
        pick_id: int,
        seleccion: str,
        linea: float,
        valor_proyectado: float | None,
        confianza: float | None,
    ) -> None:
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    UPDATE picks
                    SET seleccion = ?, linea = ?, valor_proyectado = ?, confianza = ?
                    WHERE id = ?
                    """,
                    (seleccion, linea, valor_proyectado, confianza, pick_id),
                )

    def actualizar_estado_pick(self, pick_id: int, estado: str) -> None:
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "UPDATE picks SET estado = ? WHERE id = ?",
                    (estado, pick_id),
                )

    def eliminar_partido(self, match_id: str) -> None:
        with contextlib.closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "DELETE FROM partidos WHERE match_id = ?",
                    (match_id,),
                )

    def listar_estadisticas_por_partido(self, match_id: str) -> list[dict[str, Any]]:
        with contextlib.closing(self._connect()) as conn:
            filas = conn.execute(
                """
                SELECT * FROM estadisticas
                WHERE match_id = ?
                ORDER BY lado ASC, bloque ASC, id ASC
                """,
                (match_id,),
            ).fetchall()
        return [dict(fila) for fila in filas]