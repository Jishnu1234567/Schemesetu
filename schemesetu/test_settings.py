"""SQLite override used only for running the automated test suite locally.

Production/development database remains MySQL (see settings.py / .env).
"""
from schemesetu.settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
