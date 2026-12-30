from pathlib import Path
import flet as ft

from db.repository import MatchRepository
from db.schema import init_db
from ui.state import AppState
from ui.views.dashboard_view import build_dashboard_view


def main(page: ft.Page) -> None:
    page.title = "App Predicciones Fútbol"
    page.window_min_width = 1024
    page.window_min_height = 680

    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = str(data_dir / "predicciones.db")

    init_db(db_path)
    state = AppState(repo=MatchRepository(db_path))
    state.cargar_partidos()

    page.add(build_dashboard_view(page, state))
    page.update()


if __name__ == "__main__":
    ft.run(main)