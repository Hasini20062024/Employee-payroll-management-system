import os
import secrets
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


class DeploymentSettingsSecurityTests(SimpleTestCase):
    settings_directory = Path(__file__).resolve().parents[1]

    def run_settings_import(self, debug, secret_key, code):
        environment = os.environ.copy()
        environment['DJANGO_SETTINGS_MODULE'] = 'config.settings'
        environment['DJANGO_DEBUG'] = debug
        environment['DJANGO_SECRET_KEY'] = secret_key
        environment['DJANGO_ALLOWED_HOSTS'] = 'localhost'
        return subprocess.run(
            [sys.executable, '-c', code],
            cwd=self.settings_directory,
            env=environment,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_production_requires_a_nonblank_secret_key(self):
        code = """
import sys
from django.core.exceptions import ImproperlyConfigured

try:
    import config.settings
except ImproperlyConfigured as error:
    if 'DJANGO_SECRET_KEY' in str(error):
        raise SystemExit(42)
    raise
raise SystemExit(0)
"""
        for secret_key in ('', '   '):
            with self.subTest(secret_key_is_blank=not secret_key.strip()):
                result = self.run_settings_import('False', secret_key, code)
                self.assertEqual(result.returncode, 42)

    def test_production_accepts_a_supplied_secret_key(self):
        secret_key = secrets.token_urlsafe(64)
        code = """
import os
import sys
import config.settings as settings

raise SystemExit(
    0 if not settings.DEBUG and settings.SECRET_KEY == os.environ['DJANGO_SECRET_KEY'] else 1
)
"""
        result = self.run_settings_import('False', secret_key, code)
        self.assertEqual(result.returncode, 0)

    def test_local_development_retains_the_fallback_key(self):
        code = """
import sys
import config.settings as settings

raise SystemExit(0 if settings.DEBUG and bool(settings.SECRET_KEY) else 1)
"""
        result = self.run_settings_import('True', '', code)
        self.assertEqual(result.returncode, 0)
