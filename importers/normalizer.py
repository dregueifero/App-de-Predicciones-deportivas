import math
import re
from datetime import date, datetime
from typing import Any

from importers.excel_mapping import COLUMNAS_PCT


def _es_vacio(valor: Any) -> bool:
    if valor is None:
        return True
    if isinstance(valor, float) and math.isnan(valor):
        return True
    if isinstance(valor, str) and valor.strip() in ("", "-", "N/A", "n/a", "null", "None"):
        return True
    return False


def parsear_texto(valor: Any) -> str | None:
    if _es_vacio(valor):
        return None
    texto = str(valor).strip()
    return texto or None


def parsear_fecha(valor: Any) -> str | None:
    if _es_vacio(valor):
        return None
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()

    texto = str(valor).strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Fecha no válida: {valor!r}")


def parsear_porcentaje(valor: Any) -> float | None:
    """Normaliza porcentajes en escala 0-100 (ej. '(65.5%)' -> 65.5)."""
    if _es_vacio(valor):
        return None
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return round(float(valor), 4)

    limpio = str(valor).strip()
    limpio = limpio.strip("()")
    limpio = limpio.replace("%", "").strip()
    limpio = re.sub(r"\s+", "", limpio)
    if "," in limpio and "." not in limpio:
        limpio = limpio.replace(",", ".")
    return round(float(limpio), 4)


def parsear_float(valor: Any, *, es_porcentaje: bool = False) -> float | None:
    if es_porcentaje:
        return parsear_porcentaje(valor)
    if _es_vacio(valor):
        return None
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return round(float(valor), 4)

    limpio = str(valor).strip().strip("()")
    if "," in limpio and "." not in limpio:
        limpio = limpio.replace(",", ".")
    return round(float(limpio), 4)


def parsear_int(valor: Any) -> int | None:
    if _es_vacio(valor):
        return None
    if isinstance(valor, bool):
        raise ValueError(f"Valor booleano no válido para entero: {valor!r}")
    if isinstance(valor, (int, float)):
        return int(round(float(valor)))
    limpio = str(valor).strip().strip("()")
    return int(round(float(limpio)))


def normalizar_fila_partido(fila: dict[str, Any]) -> dict[str, Any]:
    return {
        "match_id": parsear_texto(fila.get("match_id")),
        "fecha": parsear_fecha(fila.get("fecha")),
        "liga": parsear_texto(fila.get("liga")),
        "equipo_local": parsear_texto(fila.get("equipo_local")),
        "equipo_visita": parsear_texto(fila.get("equipo_visita")),
        "h2h_vl": parsear_int(fila.get("h2h_vl")) or 0,
        "h2h_e": parsear_int(fila.get("h2h_e")) or 0,
        "h2h_vv": parsear_int(fila.get("h2h_vv")) or 0,
        "linea_goles": parsear_float(fila.get("linea_goles")),
        "linea_tiros_puerta": parsear_float(fila.get("linea_tiros_puerta")),
        "linea_tarjetas": parsear_float(fila.get("linea_tarjetas")),
    }


def normalizar_fila_estadistica(fila: dict[str, Any]) -> dict[str, Any]:
    lado = (parsear_texto(fila.get("lado")) or "").lower()
    bloque = (parsear_texto(fila.get("bloque")) or "").lower()

    data: dict[str, Any] = {
        "match_id": parsear_texto(fila.get("match_id")),
        "lado": lado,
        "bloque": bloque,
    }

    for col, valor in fila.items():
        if col in ("match_id", "lado", "bloque"):
            continue
        if col in COLUMNAS_PCT:
            data[col] = parsear_porcentaje(valor)
        elif col in ("penales_anotados", "penales_intentados"):
            data[col] = parsear_int(valor)
        else:
            data[col] = parsear_float(valor)

    return data