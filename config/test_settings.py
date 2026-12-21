"""
Isolated test settings for running Django's automated test suite locally
even before MySQL credentials are entered into .env.

Usage:
    python manage.py test --settings=config.test_settings

Note: Production/normal execution ALWAYS uses config.settings (MySQL).
"""
from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "test_db.sqlite3",
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
