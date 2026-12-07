import os
import time
from contextlib import closing

import psycopg2
from psycopg2 import errors
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]  # signs the session cookie


def get_db():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def run(sql, params=(), fetch=False):
    """Run one SQL statement. Commits on success, always closes the connection."""
    with closing(get_db()) as conn:
        with conn, conn.cursor() as cur:  # "with conn" commits or rolls back
            cur.execute(sql, params)
            return cur.fetchone() if fetch else None


def init_db():
    """Create the users table. Retries because the database may still be starting."""
    for attempt in range(10):
        try:
            run(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id            SERIAL PRIMARY KEY,
                    username      VARCHAR(50) UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at    TIMESTAMP DEFAULT NOW()
                )
                """
            )
            return
        except psycopg2.OperationalError:
            print(f"Database not ready (attempt {attempt + 1}/10), retrying...", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not connect to the database")


init_db()


@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        else:
            try:
                run(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, generate_password_hash(password)),
                )
                flash("Account created. You can log in now.", "success")
                return redirect(url_for("login"))
            except errors.UniqueViolation:
                flash("That username is taken. Pick another one.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        row = run(
            "SELECT password_hash FROM users WHERE username = %s", (username,), fetch=True
        )
        if row and check_password_hash(row[0], password):
            session.clear()
            session["user"] = username
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", username=session["user"])


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
