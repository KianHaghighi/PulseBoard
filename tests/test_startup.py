import unittest
from unittest.mock import patch

from app import create_app
from app.config import Config


class TestConfig(Config):
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret"
    SESSION_COOKIE_SECURE = False
    AUTH0_DOMAIN = "test.auth0.com"
    AUTH0_CLIENT_ID = "test"
    AUTH0_CLIENT_SECRET = "test"


class StartupTestCase(unittest.TestCase):
    def test_create_app_starts_no_background_threads(self):
        # gunicorn forks after create_app(), which is unsafe with live threads.
        with patch("apscheduler.schedulers.background.BackgroundScheduler") as scheduler:
            create_app(TestConfig)
        scheduler.assert_not_called()

    def test_login_survives_restart(self):
        before = create_app(TestConfig).test_client()
        with before.session_transaction() as session:
            session["_user_id"] = "1"
        cookie = before.get_cookie("session").value

        after = create_app(TestConfig).test_client()
        after.set_cookie("session", cookie)
        with after.session_transaction() as session:
            self.assertEqual(session.get("_user_id"), "1")


if __name__ == "__main__":
    unittest.main()
