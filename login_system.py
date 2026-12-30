from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)

import sqlite3
import os
from werkzeug.security import (
    generate_password_hash, check_password_hash
)

app = Flask(__name__)

# Secret key: configure SECRET_KEY in Render Environment Variables
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-secret-key-before-production"
)

# Database configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "flask_project.db")


# Database connection
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Initialize database
def init_db():
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_data (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                profile_name TEXT NOT NULL
            )
        """)

        conn.commit()

    finally:
        conn.close()

# Welcome Page
@app.route("/")
def welcome():
    return render_template("welcome.html")

# Registration Page
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]
        profile_name = request.form["profile_name"].strip()

        if not username or not password or not profile_name:
            return render_template(
                "register.html",
                info="All fields are required."
            )

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO user_data
                (username, password, profile_name)
                VALUES (?, ?, ?)
            """, (username, hashed_password, profile_name))

            conn.commit()

        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                info="Username already exists. Please try another."
            )

        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")

# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db_connection()

        try:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT username, password, profile_name
                FROM user_data
                WHERE username = ?
            """, (username,))

            user = cursor.fetchone()

            if not user:
                return render_template(
                    "login.html",
                    info="Invalid username or password."
                )

            stored_password = user["password"]

            # Support existing plain-text passwords during migration.
            try:
                password_valid = check_password_hash(
                    stored_password,
                    password
                )
            except (ValueError, TypeError):
                password_valid = False

            if not password_valid:
                password_valid = stored_password == password

                # Upgrade old plain-text password after successful login.
                if password_valid:
                    new_hash = generate_password_hash(password)

                    cursor.execute("""
                        UPDATE user_data
                        SET password = ?
                        WHERE username = ?
                    """, (new_hash, username))

                    conn.commit()

            if password_valid:
                session.clear()
                session["username"] = user["username"]

                return redirect(url_for("home"))

            return render_template(
                "login.html",
                info="Invalid username or password."
            )

        finally:
            conn.close()

    return render_template("login.html")

# Home Page
@app.route("/home")
def home():

    if "username" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT profile_name
            FROM user_data
            WHERE username = ?
        """, (session["username"],))

        user = cursor.fetchone()

    finally:
        conn.close()

    if not user:
        session.clear()
        return redirect(url_for("login"))

    return render_template(
        "home.html",
        profile_name=user["profile_name"]
    )

# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("welcome"))

# Initialize database when Gunicorn imports this file
init_db()

if __name__ == "__main__":
    app.run(debug=True)