# Login app (Flask + PostgreSQL + Docker Compose)

A small register / log in / log out app. Passwords are stored hashed, never in plain text.

## Project layout

    loginapp/
    |-- app.py                Flask app (routes + database code)
    |-- requirements.txt      flask, psycopg2-binary, gunicorn
    |-- Dockerfile            builds the web image
    |-- docker-compose.yml    web + db, network and volume
    |-- .dockerignore         keeps .env, .git, caches out of the image
    |-- .env.example          copy to .env and set your own values
    |-- templates/            login, register, dashboard pages
    `-- static/style.css

## Run it

    cp .env.example .env          # then edit the passwords and SECRET_KEY
    docker compose up -d --build
    docker compose logs -f web

Open http://localhost:8080, create an account, then log in.

## Stop it

    docker compose down           # keeps the users (volume dbdata)
    docker compose down -v        # also deletes the users

## Look inside the database

    docker compose exec db psql -U appuser -d appdb -c "SELECT id, username FROM users;"

## How the pieces connect (see sections 3, 4 and 11 of the Docker guide)

- Network: `web` reaches Postgres at host `db` (the service name), not `localhost`.
- Volume: `dbdata` holds the Postgres files, so users survive `down` and `up`.
- depends_on + healthcheck: `web` starts only after `pg_isready` succeeds.
- Port mapping: host 8080 -> container 5000.
- The app uses gunicorn instead of `python app.py`, because Flask's built-in server is for development only.
