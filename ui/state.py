from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from db.repository import MatchRepository
from domain.predictor import (
    MERCADO_A_COLUMNA_PARTIDO,
    calcular_confianza,
    calcular_valor_proyectado,
    sugerir_seleccion,
)
from domain.recalculo import recalcular_picks_partido
from importers.excel_importer import ResultadoImportacion, importar_excel_partidos


@dataclass
class AppState:
    repo: MatchRepository
    partidos: list[dict[str, Any]] = field(default_factory=list)
    partido_actual: dict[str, Any] | None = None
    estadisticas_actuales: list[dict[str, Any]] = field(default_factory=list)
    picks_actuales: list[dict[str, Any]] = field(default_factory=list)
    ultimo_resultado: ResultadoImportacion | None = None
    mensaje: str = ""

    def _obtener_estadisticas(self, match_id: str) -> list[dict[str, Any]]:
        for nombre in (
            "listar_estadisticas_por_partido",
            "obtener_estadisticas_partido",
            "listar_estadisticas",
        ):
            fn = getattr(self.repo, nombre, None)
            if callable(fn):
                return list(fn(match_id))
        return []

    def _crear_pick_seguro(self, payload: dict[str, Any]) -> None:
        for nombre in ("crear_pick", "insertar_pick", "guardar_pick", "upsert_pick"):
            fn = getattr(self.repo, nombre, None)
            if callable(fn):
                fn(payload)
                return
        raise AttributeError(
            "MatchRepository no expone un método para crear picks "
            "(esperado: crear_pick / insertar_pick / guardar_pick / upsert_pick)."
        )

    def obtener_picks_globales(self) -> list[dict[str, Any]]:
        listar_todos = getattr(self.repo, "listar_todos_los_picks", None)
        if callable(listar_todos):
            return list(listar_todos())

        acumulado: list[dict[str, Any]] = []
        for partido in self.partidos:
            mid = partido.get("match_id")
            if mid:
                acumulado.extend(self.repo.listar_picks_por_partido(mid))
        return acumulado

    def importar_y_refrescar(self, ruta_excel: str | Path) -> ResultadoImportacion:
        resultado = importar_excel_partidos(ruta_excel, self.repo, recalcular=True)
        self.ultimo_resultado = resultado
        self.cargar_partidos()

        if resultado.match_ids:
            self.seleccionar_partido(resultado.match_ids[0])
        elif self.partidos:
            self.seleccionar_partido(self.partidos[0]["match_id"])
        else:
            self.partido_actual = None
            self.estadisticas_actuales = []
            self.picks_actuales = []

        self.mensaje = (
            f"Importados: {resultado.partidos_importados} partidos, "
            f"{resultado.estadisticas_importadas} stats, "
            f"{resultado.picks_recalculados} picks recalculados."
        )
        return resultado

    def cargar_partidos(self) -> None:
        self.partidos = self.repo.listar_partidos()

    def seleccionar_partido(self, match_id: str) -> None:
        self.partido_actual = self.repo.obtener_partido(match_id)
        self.estadisticas_actuales = self._obtener_estadisticas(match_id)
        self.picks_actuales = self.repo.listar_picks_por_partido(match_id)

    def generar_predicciones_partido(self, match_id: str) -> int:
        partido = self.repo.obtener_partido(match_id)
        if partido is None:
            return 0

        estadisticas = self._obtener_estadisticas(match_id)
        picks_existentes = self.repo.listar_picks_por_partido(match_id)
        mercados_existentes = {p.get("mercado") for p in picks_existentes}

        creados = 0
        for mercado, col_linea in MERCADO_A_COLUMNA_PARTIDO.items():
            if mercado in mercados_existentes:
                continue
            linea = partido.get(col_linea)
            proy = calcular_valor_proyectado(mercado, estadisticas)
            if linea is None or proy is None:
                continue

            seleccion = sugerir_seleccion(linea, proy)
            confianza = calcular_confianza(seleccion, linea, proy)
            self._crear_pick_seguro(
                {
                    "match_id": match_id,
                    "mercado": mercado,
                    "seleccion": seleccion,
                    "linea": linea,
                    "valor_proyectado": proy,
                    "confianza": confianza,
                    "estado": "pendiente",
                }
            )
            creados += 1

        recalcular_picks_partido(self.repo, match_id)
        self.seleccionar_partido(match_id)
        self.mensaje = (
            f"Predicciones generadas: {creados} nuevas "
            f"(total picks en {match_id}: {len(self.picks_actuales)})."
        )
        return creados

    def actualizar_lineas_y_recalcular(
        self,
        match_id: str,
        linea_goles: float | None,
        linea_tiros_puerta: float | None,
        linea_tarjetas: float | None,
    ) -> None:
        partido = self.repo.obtener_partido(match_id)
        if partido is None:
            return
        partido["linea_goles"] = linea_goles
        partido["linea_tiros_puerta"] = linea_tiros_puerta
        partido["linea_tarjetas"] = linea_tarjetas
        self.repo.upsert_partido(partido)
        recalcular_picks_partido(self.repo, match_id)
        self.seleccionar_partido(match_id)

    def cambiar_estado_pick(self, pick_id: int, match_id: str, estado: str) -> None:
        self.repo.actualizar_estado_pick(pick_id, estado)
        self.picks_actuales = self.repo.listar_picks_por_partido(match_id)