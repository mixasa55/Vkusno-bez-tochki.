"""Add a local account, keeping the password out of the command line."""

import argparse
from getpass import getpass

import psycopg

from recipes.config import get_settings
from recipes.services.auth_service import hasher

parser = argparse.ArgumentParser()
parser.add_argument("login")
parser.add_argument("--role", choices=["author", "reader"], default="author")
args = parser.parse_args()
password = getpass("Пароль (12–128 знаков): ")
if not 12 <= len(password) <= 128:
    raise SystemExit("Недопустимая длина")
with psycopg.connect(str(get_settings().database_url)) as conn:
    conn.execute(
        "INSERT INTO account(login,role,password_hash) VALUES(%s,%s,%s)",
        (args.login, args.role, hasher.hash(password)),
    )
