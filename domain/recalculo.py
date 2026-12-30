from typing import Any

from db.repository import MatchRepository
from domain.predictor import recalcular_pick


def recalcular_picks_partido(
    repo: MatchRepository,
    match_id: str,
) -> list[dict[str, Any]]:
    """Recalcula y persiste solo los picks pendientes de un partido."""
    partido = repo.obtener_partido(match_id)
    if partido is None:
        return []

    estadisticas = repo.listar_estadisticas_por_partido(match_id)
    picks = repo.listar_picks_por_partido(match_id)
    actualizados: list[dict[str, Any]] = []

    for pick in picks:
        if pick.get("estado") != "pendiente":
            continue

        nuevo_pick = recalcular_pick(pick, partido, estadisticas)
        cambio_proyeccion = (
            nuevo_pick.get("linea"),
            nuevo_pick.get("valor_proyectado"),
            nuevo_pick.get("confianza"),
        ) != (
            pick.get("linea"),
            pick.get("valor_proyectado"),
            pick.get("confianza"),
        )

        if cambio_proyeccion:
            repo.actualizar_pick_proyeccion(
                pick_id=pick["id"],
                linea=nuevo_pick["linea"],
                valor_proyectado=nuevo_pick["valor_proyectado"],
                confianza=nuevo_pick["confianza"],
            )
            actualizados.append(nuevo_pick)

    return actualizados