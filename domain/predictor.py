from typing import Any

MERCADO_A_COLUMNA_PARTIDO = {
    "goles": "linea_goles",
    "tiros_puerta": "linea_tiros_puerta",
    "tarjetas": "linea_tarjetas",
}

MERCADO_A_METRICAS = {
    "tiros_puerta": ("remates_puerta",),
    "tarjetas": ("tarjetas",),
}

PRIORIDAD_BLOQUES = ("todos", "ultimos_5", "todos_lv", "ultimos_5_lv")


def _buscar_fila_bloque(
    estadisticas: list[dict[str, Any]],
    lado: str,
    bloque: str,
) -> dict[str, Any] | None:
    for fila in estadisticas:
        if fila.get("lado") == lado and fila.get("bloque") == bloque:
            return fila
    return None


def calcular_valor_proyectado(
    mercado: str,
    estadisticas: list[dict[str, Any]],
) -> float | None:
    """Estima el valor esperado del mercado a partir de promedios por partido."""
    if not estadisticas:
        return None

    bloque_elegido = next(
        (
            bloque
            for bloque in PRIORIDAD_BLOQUES
            if _buscar_fila_bloque(estadisticas, "local", bloque) is not None
            and _buscar_fila_bloque(estadisticas, "visita", bloque) is not None
        ),
        None,
    )
    if bloque_elegido is None:
        return None

    fila_local = _buscar_fila_bloque(estadisticas, "local", bloque_elegido)
    fila_visita = _buscar_fila_bloque(estadisticas, "visita", bloque_elegido)
    if fila_local is None or fila_visita is None:
        return None

    if mercado == "goles":
        gf_l, gc_l = fila_local.get("goles_anotados"), fila_local.get("goles_recibidos")
        gf_v, gc_v = fila_visita.get("goles_anotados"), fila_visita.get("goles_recibidos")
        if None in (gf_l, gc_l, gf_v, gc_v):
            return None
        exp_local = (gf_l + gc_v) / 2.0
        exp_visita = (gf_v + gc_l) / 2.0
        return round(exp_local + exp_visita, 4)

    columnas = MERCADO_A_METRICAS.get(mercado)
    if not columnas:
        return None

    col = columnas[0]
    val_l, val_v = fila_local.get(col), fila_visita.get(col)
    if val_l is None or val_v is None:
        return None
    return round(val_l + val_v, 4)


def sugerir_seleccion(linea: float | None, valor_proyectado: float | None) -> str:
    if linea is None or valor_proyectado is None:
        return "alta"
    return "alta" if valor_proyectado >= linea else "baja"


def calcular_confianza(
    seleccion: str,
    linea: float | None,
    valor_proyectado: float | None,
    escala_max: float = 1.0,
) -> float | None:
    """Calcula una confianza acotada en [0.0, 1.0] según el margen a favor."""
    if linea is None or valor_proyectado is None:
        return None

    if seleccion == "alta":
        margen = valor_proyectado - linea
    elif seleccion == "baja":
        margen = linea - valor_proyectado
    else:
        raise ValueError(f"Selección no soportada: {seleccion}")

    confianza = 0.5 + (margen / (2.0 * escala_max))
    return round(max(0.0, min(1.0, confianza)), 4)


def recalcular_pick(
    pick: dict[str, Any],
    partido: dict[str, Any],
    estadisticas: list[dict[str, Any]],
) -> dict[str, Any]:
    """Recalcula línea, valor proyectado y confianza solo si el pick está pendiente."""
    actualizado = dict(pick)
    if actualizado.get("estado") != "pendiente":
        return actualizado

    mercado = actualizado["mercado"]
    columna_linea = MERCADO_A_COLUMNA_PARTIDO.get(mercado)
    nueva_linea = partido.get(columna_linea) if columna_linea else None
    linea_vigente = nueva_linea if nueva_linea is not None else actualizado.get("linea")

    valor_proyectado = calcular_valor_proyectado(mercado, estadisticas)
    confianza = calcular_confianza(
        seleccion=actualizado["seleccion"],
        linea=linea_vigente,
        valor_proyectado=valor_proyectado,
    )

    actualizado["linea"] = linea_vigente
    actualizado["valor_proyectado"] = valor_proyectado
    actualizado["confianza"] = confianza
    return actualizado