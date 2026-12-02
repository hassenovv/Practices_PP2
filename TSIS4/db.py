"""TSIS4 - PostgreSQL access with psycopg2.

Every function catches database errors, so the game still works (without
a leaderboard) when PostgreSQL is not running. `last_error` holds the
reason of the most recent failure.
"""
import config

try:
    import psycopg2
except ImportError:          # psycopg2 not installed
    psycopg2 = None

last_error = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id       SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS game_sessions (
    id            SERIAL PRIMARY KEY,
    player_id     INTEGER REFERENCES players(id),
    score         INTEGER   NOT NULL,
    level_reached INTEGER   NOT NULL,
    played_at     TIMESTAMP DEFAULT NOW()
);
"""


def _connect():
    if psycopg2 is None:
        raise RuntimeError("psycopg2 is not installed (pip install psycopg2-binary)")
    return psycopg2.connect(connect_timeout=3, **config.DB_PARAMS)


def _run(work, default):
    """Open a connection, run work(cursor), commit. Return `default` on error."""
    global last_error
    conn = None
    try:
        conn = _connect()
        with conn:                       # commits on success, rolls back on error
            with conn.cursor() as cur:
                result = work(cur)
        last_error = None
        return result
    except Exception as exc:             # connection refused, bad password, ...
        last_error = str(exc).strip().splitlines()[0] if str(exc).strip() else repr(exc)
        return default
    finally:
        if conn is not None:
            conn.close()


def init_db():
    """Create the tables if they do not exist. True if the DB is reachable."""
    return _run(lambda cur: cur.execute(SCHEMA) or True, False)


def save_result(username, score, level_reached):
    """Store one finished game (creates the player on first use)."""
    def work(cur):
        cur.execute("INSERT INTO players (username) VALUES (%s) ON CONFLICT (username) DO NOTHING", (username,))
        cur.execute("SELECT id FROM players WHERE username = %s", (username,))
        player_id = cur.fetchone()[0]
        cur.execute("INSERT INTO game_sessions (player_id, score, level_reached) VALUES (%s, %s, %s)",
                    (player_id, score, level_reached))
        return True
    return _run(work, False)


def top10():
    """Top 10 all-time scores: list of (username, score, level, played_at)."""
    def work(cur):
        cur.execute("""SELECT p.username, s.score, s.level_reached, s.played_at
                       FROM game_sessions s JOIN players p ON p.id = s.player_id
                       ORDER BY s.score DESC, s.played_at ASC LIMIT 10""")
        return cur.fetchall()
    return _run(work, [])


def personal_best(username):
    """Best score of this player, 0 if none, None if the DB is unavailable."""
    def work(cur):
        cur.execute("""SELECT COALESCE(MAX(s.score), 0)
                       FROM game_sessions s JOIN players p ON p.id = s.player_id
                       WHERE p.username = %s""", (username,))
        return cur.fetchone()[0]
    return _run(work, None)
