HOJA_PARTIDOS = "partidos"
HOJA_ESTADISTICAS = "estadisticas"

COLUMNAS_PARTIDO: tuple[str, ...] = (
    "match_id",
    "fecha",
    "liga",
    "equipo_local",
    "equipo_visita",
    "h2h_vl",
    "h2h_e",
    "h2h_vv",
    "linea_goles",
    "linea_tiros_puerta",
    "linea_tarjetas",
)

COLUMNAS_PCT: frozenset[str] = frozenset(
    {
        "pct_ganados",
        "pct_ambos_marcan",
        "pct_mas_2_5",
        "pct_marco_primero",
        "pct_recibio_primero",
        "pct_gana_empata",
        "pct_ganador_1h",
        "pct_valla_invicta",
    }
)

COLUMNAS_FLOAT_ESTADISTICAS: tuple[str, ...] = (
    *COLUMNAS_PCT,
    "goles_anotados",
    "goles_recibidos",
    "xg",
    "xga",
    "remates",
    "remates_puerta",
    "corners",
    "tarjetas",
)

COLUMNAS_INT_ESTADISTICAS: tuple[str, ...] = (
    "penales_anotados",
    "penales_intentados",
)

LADOS_VALIDOS: frozenset[str] = frozenset({"local", "visita"})
BLOQUES_VALIDOS: frozenset[str] = frozenset(
    {"todos", "ultimos_5", "todos_lv", "ultimos_5_lv"}
)