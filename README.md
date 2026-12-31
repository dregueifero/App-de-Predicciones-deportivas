# App de Predicciones Deportivas (Fútbol)

Aplicación de escritorio en **Python + Flet** con persistencia en **SQLite** para importar plantillas Excel (`.xlsx`), calcular proyecciones de mercados (`goles`, `tiros_puerta`, `tarjetas`), recalcular picks pendientes y llevar el seguimiento de aciertos tanto por partido como a nivel global.

## Estructura principal

* `app.py`: punto de entrada de la aplicación Flet.
* `db/repository.py`: acceso a SQLite (`MatchRepository`), incluyendo consultas por partido y globales (`listar_todos_los_picks`) y persistencia de recálculos (`actualizar_pick_recalculado`).
* `domain/predictor.py`: cálculo de proyecciones, selección sugerida y confianza.
* `domain/recalculo.py`: recálculo de picks en estado `pendiente` sin alterar picks resueltos (`W`, `L`, `push`).
* `importers/excel_importer.py`: importación de partidos y estadísticas desde `.xlsx`.
* `ui/state.py`: estado reactivo de la sesión (`AppState`).
* `ui/views/dashboard_view.py`: vista principal con métricas de **Partido** y **Global**.
* `tests/`: pruebas unitarias del repositorio, estado y recálculo.

## Ejecución

1. Instala las dependencias del entorno (Python 3.11+ recomendado, `flet` y librerías de lectura Excel usadas por el importador).
2. Inicia la aplicación desde la raíz del proyecto:

```bash
python app.py