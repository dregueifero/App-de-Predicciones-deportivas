from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from db.repository import MatchRepository
from domain.recalculo import recalcular_picks_partido
from importers.excel_mapping import (
    BLOQUES_VALIDOS,
    HOJA_ESTADISTICAS,
    HOJA_PARTIDOS,
    LADOS_VALIDOS,
)
from importers.normalizer import (
    normalizar_fila_estadistica,
    normalizar_fila_partido,
)


@dataclass
class ResultadoImportacion:
    partidos_importados: int = 0
    estadisticas_importadas: int = 0
    picks_recalculados: int = 0
    match_ids: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


def _leer_hoja_como_dicts(ruta_xlsx: Path, nombre_hoja: str) -> list[dict[str, Any]]:
    wb = load_workbook(filename=ruta_xlsx, data_only=True, read_only=True)
    try:
        if nombre_hoja not in wb.sheetnames:
            raise ValueError(f"Falta la hoja obligatoria '{nombre_hoja}' en el Excel.")
        ws = wb[nombre_hoja]
        filas = ws.iter_rows(values_only=True)
        encabezados_raw = next(filas, None)
        if not encabezados_raw:
            return []

        encabezados = [
            str(col).strip() if col is not None else ""
            for col in encabezados_raw
        ]
        registros: list[dict[str, Any]] = []
        for fila in filas:
            if fila is None or all(celda is None for celda in fila):
                continue
            registro = {
                encabezados[idx]: fila[idx]
                for idx in range(min(len(encabezados), len(fila)))
                if encabezados[idx]
            }
            registros.append(registro)
        return registros
    finally:
        wb.close()


def importar_excel_partidos(
    ruta_excel: str | Path,
    repo: MatchRepository,
    *,
    recalcular: bool = True,
) -> ResultadoImportacion:
    """Importa partidos y estadísticas desde la plantilla Excel y recalcula picks pendientes."""
    ruta = Path(ruta_excel)
    resultado = ResultadoImportacion()

    filas_partidos = _leer_hoja_como_dicts(ruta, HOJA_PARTIDOS)
    filas_estadisticas = _leer_hoja_como_dicts(ruta, HOJA_ESTADISTICAS)

    partidos_vistos: set[str] = set()
    for fila in filas_partidos:
        partido = normalizar_fila_partido(fila)
        match_id = partido.get("match_id")
        if not match_id:
            resultado.errores.append("Fila de partidos omitida por falta de match_id.")
            continue
        repo.upsert_partido(partido)
        resultado.partidos_importados += 1
        partidos_vistos.add(match_id)

    for fila in filas_estadisticas:
        stat = normalizar_fila_estadistica(fila)
        match_id = stat.get("match_id")
        if not match_id:
            resultado.errores.append("Fila de estadísticas omitida por falta de match_id.")
            continue
        if stat.get("lado") not in LADOS_VALIDOS:
            resultado.errores.append(
                f"{match_id}: lado inválido '{stat.get('lado')}'."
            )
            continue
        if stat.get("bloque") not in BLOQUES_VALIDOS:
            resultado.errores.append(
                f"{match_id}: bloque inválido '{stat.get('bloque')}'."
            )
            continue
        repo.upsert_estadistica(stat)
        resultado.estadisticas_importadas += 1
        partidos_vistos.add(match_id)

    resultado.match_ids = sorted(partidos_vistos)

    if recalcular:
        for match_id in resultado.match_ids:
            actualizados = recalcular_picks_partido(repo, match_id)
            resultado.picks_recalculados += len(actualizados)

    return resultado