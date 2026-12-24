"""Create the project's PostgreSQL user and database. Run once.

Run with: uv run python scripts/create_db.py

Asks for the password of the PostgreSQL admin user (postgres), which is used for
this one connection and never saved. The new user has no admin rights. Its
password comes from .env, which is created if it is missing.
Set ADMIN_DATABASE_URL to use another server.
"""

import getpass
import os
import secrets
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg import sql
from sqlalchemy.engine import make_url

ENV = Path(__file__).parent.parent / ".env"


def main():
    if not ENV.exists():
        password = secrets.token_urlsafe(24)
        ENV.write_text(
            f"DATABASE_URL=postgresql+psycopg://bricks:{password}@localhost:5432/bricks\n"
        )
        print("Created .env with a new random password for the bricks user.")
    url = make_url(dotenv_values(ENV)["DATABASE_URL"])

    admin = os.environ.get("ADMIN_DATABASE_URL")
    if admin:
        conn = psycopg.connect(admin, autocommit=True)
    else:
        conn = psycopg.connect(
            host=url.host, port=url.port, user="postgres", dbname="postgres",
            password=getpass.getpass("Password for PostgreSQL user postgres (hidden): "),
            autocommit=True,
        )
    with conn:
        role, db = sql.Identifier(url.username), sql.Identifier(url.database)
        if conn.execute("select 1 from pg_roles where rolname = %s", [url.username]).fetchone():
            print(f"User {url.username} already exists, left unchanged.")
        else:
            conn.execute(
                sql.SQL("create role {} login password {}").format(role, sql.Literal(url.password))
            )
            print(f"Created user {url.username}.")
        if conn.execute("select 1 from pg_database where datname = %s", [url.database]).fetchone():
            print(f"Database {url.database} already exists, left unchanged.")
        else:
            conn.execute(sql.SQL("create database {} owner {}").format(db, role))
            print(f"Created database {url.database}.")


if __name__ == "__main__":
    main()
