# TSIS4 - Snake with PostgreSQL

Setup
1. `pip install pygame psycopg2-binary`
2. Create the database once: `psql -U postgres -c "CREATE DATABASE snake_db;"`
   (tables are created automatically on start, or run `schema.sql`)
3. DB login defaults: host localhost, db snake_db, user postgres, password postgres.
   Change with env vars `DB_HOST DB_PORT DB_NAME DB_USER DB_PASSWORD`.
4. `python main.py`  (the game still runs without a database, just without leaderboard)

Controls: arrows / WASD, Esc ends the game.
Items: poison (dark red, white X) shortens the snake by 2; power-ups F = speed boost,
S = slow motion (5 s each), O = shield (ignores the next wall/self hit).
Obstacle blocks (brown) appear from level 3.
