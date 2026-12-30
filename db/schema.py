import contextlib
import sqlite3


def init_db(db_path: str) -> None:
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        with conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS partidos (
                    match_id TEXT PRIMARY KEY,
                    fecha TEXT NOT NULL,
                    liga TEXT NOT NULL,
                    equipo_local TEXT NOT NULL,
                    equipo_visita TEXT NOT NULL,
                    h2h_vl INTEGER DEFAULT 0,
                    h2h_e INTEGER DEFAULT 0,
                    h2h_vv INTEGER DEFAULT 0,
                    linea_goles REAL,
                    linea_tiros_puerta REAL,
                    linea_tarjetas REAL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS estadisticas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_id TEXT NOT NULL,
                    lado TEXT NOT NULL CHECK (lado IN ('local', 'visita')),
                    bloque TEXT NOT NULL CHECK (
                        bloque IN ('todos', 'ultimos_5', 'todos_lv', 'ultimos_5_lv')
                    ),
                    pct_ganados REAL,
                    pct_ambos_marcan REAL,
                    pct_mas_2_5 REAL,
                    pct_marco_primero REAL,
                    pct_recibio_primero REAL,
                    pct_gana_empata REAL,
                    pct_ganador_1h REAL,
                    pct_valla_invicta REAL,
                    goles_anotados REAL,
                    goles_recibidos REAL,
                    xg REAL,
                    xga REAL,
                    remates REAL,
                    remates_puerta REAL,
                    corners REAL,
                    tarjetas REAL,
                    penales_anotados INTEGER,
                    penales_intentados INTEGER,
                    UNIQUE(match_id, lado, bloque),
                    FOREIGN KEY (match_id) REFERENCES partidos(match_id) ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS picks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_id TEXT NOT NULL,
                    mercado TEXT NOT NULL CHECK (
                        mercado IN ('goles', 'tiros_puerta', 'tarjetas')
                    ),
                    seleccion TEXT NOT NULL CHECK (seleccion IN ('alta', 'baja')),
                    linea REAL NOT NULL,
                    valor_proyectado REAL,
                    confianza REAL,
                    estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (
                        estado IN ('pendiente', 'W', 'L', 'push')
                    ),
                    FOREIGN KEY (match_id) REFERENCES partidos(match_id) ON DELETE CASCADE
                )
            """)