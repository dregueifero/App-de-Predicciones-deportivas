from pathlib import Path
from typing import Any
import flet as ft

from domain.predictor import MERCADO_A_COLUMNA_PARTIDO, calcular_valor_proyectado
from ui.state import AppState

try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:  # pragma: no cover
    tk = None
    filedialog = None


def _elegir_xlsx_windows() -> str | None:
    if tk is None or filedialog is None:
        return None
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        ruta = filedialog.askopenfilename(
            title="Seleccionar plantilla Excel",
            filetypes=[("Excel (*.xlsx)", "*.xlsx"), ("Todos los archivos", "*.*")],
        )
        return ruta or None
    finally:
        root.destroy()


def _formatear_confianza(valor: Any) -> str:
    if valor is None:
        return "-"
    num = float(valor)
    pct = num * 100.0 if 0.0 <= num <= 1.0 else num
    return f"{pct:.1f}%"


def _parse_opt_float(raw: str) -> float | None:
    limpio = raw.strip().replace(",", ".")
    return float(limpio) if limpio else None


def _color_estado(estado: str) -> str:
    return {
        "W": ft.Colors.GREEN_700,
        "L": ft.Colors.RED_700,
        "push": ft.Colors.AMBER_700,
        "pendiente": ft.Colors.BLUE_GREY_700,
    }.get(estado, ft.Colors.BLUE_GREY_700)


def _pad(horizontal: float = 0, vertical: float = 0) -> Any:
    padding_cls = getattr(ft, "Padding", None)
    if padding_cls is not None and hasattr(padding_cls, "symmetric"):
        return padding_cls.symmetric(horizontal=horizontal, vertical=vertical)
    if hasattr(ft.padding, "symmetric"):
        return ft.padding.symmetric(horizontal=horizontal, vertical=vertical)
    return ft.padding.only(
        left=horizontal,
        right=horizontal,
        top=vertical,
        bottom=vertical,
    )


def _borde_color(width: float, color: str) -> Any:
    return None


def build_dashboard_view(page: ft.Page, state: AppState) -> ft.Control:
    resumen_texto = ft.Text(state.mensaje or "Listo para importar Excel.")
    lista_partidos = ft.ListView(expand=True, spacing=6, auto_scroll=False)
    resumen_mercados = ft.Row(wrap=True, spacing=8)
    panel_picks = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
    titulo_partido = ft.Text("Selecciona un partido", size=18, weight=ft.FontWeight.BOLD)
    lineas_texto = ft.Text("")

    linea_goles_input = ft.TextField(label="Línea goles", width=120)
    linea_tiros_input = ft.TextField(label="Línea tiros puerta", width=140)
    linea_tarjetas_input = ft.TextField(label="Línea tarjetas", width=130)

    def _on_cambiar_estado(pick_id: int, match_id: str, nuevo_estado: str) -> None:
        state.cambiar_estado_pick(pick_id, match_id, nuevo_estado)
        refrescar_picks()

    def refrescar_picks() -> None:
        panel_picks.controls.clear()
        resumen_mercados.controls.clear()
        partido = state.partido_actual
        if not partido:
            titulo_partido.value = "Selecciona un partido"
            lineas_texto.value = ""
            linea_goles_input.value = ""
            linea_tiros_input.value = ""
            linea_tarjetas_input.value = ""
            page.update()
            return

        match_id = partido["match_id"]
        titulo_partido.value = (
            f"{match_id} | {partido.get('liga', '')} | "
            f"{partido.get('equipo_local', '')} vs {partido.get('equipo_visita', '')}"
        )
        lineas_texto.value = (
            f"Fecha: {partido.get('fecha', '-')}  |  "
            f"H2H: {partido.get('h2h_vl', 0)}-{partido.get('h2h_e', 0)}-{partido.get('h2h_vv', 0)}"
        )
        linea_goles_input.value = (
            "" if partido.get("linea_goles") is None else str(partido["linea_goles"])
        )
        linea_tiros_input.value = (
            ""
            if partido.get("linea_tiros_puerta") is None
            else str(partido["linea_tiros_puerta"])
        )
        linea_tarjetas_input.value = (
            "" if partido.get("linea_tarjetas") is None else str(partido["linea_tarjetas"])
        )

        # Resumen de proyecciones por mercado (aunque aún no haya picks guardados)
        for mercado, col_linea in MERCADO_A_COLUMNA_PARTIDO.items():
            proy = calcular_valor_proyectado(mercado, state.estadisticas_actuales)
            linea = partido.get(col_linea)
            diff = (
                f" ({float(proy) - float(linea):+.2f})"
                if proy is not None and linea is not None
                else ""
            )
            resumen_mercados.controls.append(
                ft.Container(
                    padding=_pad(horizontal=10, vertical=6),
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border_radius=6,
                    content=ft.Text(
                        f"{mercado.upper()}: proy {proy if proy is not None else '-'} vs línea {linea if linea is not None else '-'}{diff}",
                        size=12,
                    ),
                )
            )

        if not state.picks_actuales:
            panel_picks.controls.append(
                ft.Text(
                    "No hay picks guardados para este partido. Pulsa 'Generar predicciones' para crearlos.",
                    italic=True,
                )
            )
        else:
            for pick in state.picks_actuales:
                pick_id = pick["id"]
                estado = pick.get("estado", "pendiente")
                seleccion = str(pick.get("seleccion", "")).upper()
                mercado = str(pick.get("mercado", "")).upper()
                linea = pick.get("linea")
                proy = pick.get("valor_proyectado")
                diff_txt = (
                    f" ({float(proy) - float(linea):+.2f} vs línea)"
                    if proy is not None and linea is not None
                    else ""
                )
                color_badge = _color_estado(estado)

                def _btn(label: str, nuevo_estado: str, pid: int = pick_id) -> ft.Control:
                    return ft.Button(
                        label,
                        disabled=(estado == nuevo_estado),
                        on_click=lambda _, s=nuevo_estado, id_pick=pid: _on_cambiar_estado(
                            id_pick, match_id, s
                        ),
                    )

                panel_picks.controls.append(
                    ft.Card(
                        content=ft.Container(
                            padding=12,
                            border=_borde_color(1, color_badge),
                            border_radius=8,
                            content=ft.Column(
                                spacing=6,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(
                                                f"{mercado} · {seleccion}",
                                                weight=ft.FontWeight.BOLD,
                                                size=15,
                                            ),
                                            ft.Container(
                                                padding=_pad(horizontal=8, vertical=3),
                                                bgcolor=color_badge,
                                                border_radius=6,
                                                content=ft.Text(
                                                    estado.upper(),
                                                    color=ft.Colors.WHITE,
                                                    size=12,
                                                ),
                                            ),
                                        ],
                                    ),
                                    ft.Row(
                                        wrap=True,
                                        spacing=16,
                                        controls=[
                                            ft.Text(f"Proyección: {proy}{diff_txt}"),
                                            ft.Text(f"Línea: {linea}"),
                                            ft.Text(
                                                f"Confianza: {_formatear_confianza(pick.get('confianza'))}",
                                                weight=ft.FontWeight.W_600,
                                            ),
                                        ],
                                    ),
                                    ft.Row(
                                        spacing=6,
                                        controls=[
                                            _btn("W", "W"),
                                            _btn("L", "L"),
                                            _btn("Push", "push"),
                                            _btn("Pend", "pendiente"),
                                        ],
                                    ),
                                ],
                            ),
                        )
                    )
                )
        page.update()

    def refrescar_partidos() -> None:
        lista_partidos.controls.clear()
        activo_id = (
            state.partido_actual.get("match_id")
            if isinstance(state.partido_actual, dict)
            else None
        )
        if not state.partidos:
            lista_partidos.controls.append(
                ft.Text("Sin partidos cargados", italic=True)
            )
        else:
            for p in state.partidos:
                mid = p["match_id"]

                def _seleccionar(match_id: str):
                    def _on_click(_: ft.ControlEvent) -> None:
                        state.seleccionar_partido(match_id)
                        refrescar_partidos()
                        refrescar_picks()

                    return _on_click

                lista_partidos.controls.append(
                    ft.ListTile(
                        selected=(mid == activo_id),
                        title=ft.Text(f"{mid}: {p.get('equipo_local')} vs {p.get('equipo_visita')}"),
                        subtitle=ft.Text(f"{p.get('fecha', '')} · {p.get('liga', '')}"),
                        on_click=_seleccionar(mid),
                    )
                )
        if page.controls:
            page.update()

    def on_generar_click(_: ft.ControlEvent) -> None:
        if not state.partido_actual:
            return
        try:
            state.generar_predicciones_partido(state.partido_actual["match_id"])
            resumen_texto.value = state.mensaje
        except Exception as exc:
            resumen_texto.value = f"Error al generar predicciones: {exc}"
        refrescar_picks()

    def on_recalcular_click(_: ft.ControlEvent) -> None:
        if not state.partido_actual:
            return
        try:
            goles = _parse_opt_float(linea_goles_input.value or "")
            tiros = _parse_opt_float(linea_tiros_input.value or "")
            tarjetas = _parse_opt_float(linea_tarjetas_input.value or "")
        except ValueError:
            resumen_texto.value = "Revisa las líneas: usa números válidos (ej. 2.5)."
            page.update()
            return

        state.actualizar_lineas_y_recalcular(
            match_id=state.partido_actual["match_id"],
            linea_goles=goles,
            linea_tiros_puerta=tiros,
            linea_tarjetas=tarjetas,
        )
        resumen_texto.value = "Líneas actualizadas y picks pendientes recalculados."
        refrescar_picks()

    plantilla_defecto = Path("plantilla_predicciones_futbol_v1.xlsx")
    ruta_excel_input = ft.TextField(
        label="Ruta del archivo .xlsx",
        value=str(plantilla_defecto) if plantilla_defecto.exists() else "",
        expand=True,
    )

    def ejecutar_importacion(ruta_raw: str) -> None:
        ruta = ruta_raw.strip().strip('"')
        if not ruta:
            resumen_texto.value = "Indica o selecciona un archivo .xlsx."
            page.update()
            return
        if not Path(ruta).exists():
            resumen_texto.value = f"No se encontró el archivo: {ruta}"
            page.update()
            return

        res = state.importar_y_refrescar(ruta)
        resumen_texto.value = state.mensaje + (
            f" Errores: {len(res.errores)}" if res.errores else ""
        )
        refrescar_partidos()
        refrescar_picks()

    def on_buscar_click(_: ft.ControlEvent) -> None:
        seleccionada = _elegir_xlsx_windows()
        if not seleccionada:
            return
        ruta_excel_input.value = seleccionada
        ejecutar_importacion(seleccionada)

    barra_superior = ft.Column(
        spacing=6,
        controls=[
            ft.Row(
                controls=[
                    ruta_excel_input,
                    ft.Button("Examinar...", on_click=on_buscar_click),
                    ft.Button(
                        "Importar Excel y recalcular",
                        on_click=lambda _: ejecutar_importacion(ruta_excel_input.value or ""),
                    ),
                ],
            ),
            resumen_texto,
        ],
    )

    columna_izquierda = ft.Container(
        width=320,
        padding=10,
        content=ft.Column(
            expand=True,
            controls=[
                ft.Text("Partidos", size=16, weight=ft.FontWeight.BOLD),
                ft.Divider(height=1),
                lista_partidos,
            ],
        ),
    )

    columna_derecha = ft.Container(
        expand=True,
        padding=10,
        content=ft.Column(
            expand=True,
            spacing=10,
            controls=[
                titulo_partido,
                lineas_texto,
                resumen_mercados,
                ft.Row(
                    wrap=True,
                    spacing=8,
                    controls=[
                        linea_goles_input,
                        linea_tiros_input,
                        linea_tarjetas_input,
                    ],
                ),
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Button("Guardar y recalcular", on_click=on_recalcular_click),
                        ft.Button("Generar predicciones", on_click=on_generar_click),
                    ],
                ),
                ft.Divider(height=1),
                ft.Text("Picks del partido", size=16, weight=ft.FontWeight.BOLD),
                panel_picks,
            ],
        ),
    )

    refrescar_partidos()
    if state.partidos and state.partido_actual is None:
        state.seleccionar_partido(state.partidos[0]["match_id"])
        refrescar_partidos()
    refrescar_picks()

    return ft.Column(
        expand=True,
        controls=[
            barra_superior,
            ft.Divider(height=1),
            ft.Row(
                expand=True,
                controls=[
                    columna_izquierda,
                    ft.VerticalDivider(width=1),
                    columna_derecha,
                ],
            ),
        ],
    )