import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "postgresql://localhost/pulseboard")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sessions live in Flask's signed cookie, so logins survive restarts. This
    # needs a stable SECRET_KEY, and sessions must not hold anything private.
    SESSION_COOKIE_SECURE = os.environ.get("RENDER") is not None
    SESSION_COOKIE_SAMESITE = "Lax"

    # Auth0
    AUTH0_DOMAIN = os.environ.get("AUTH0_DOMAIN")
    AUTH0_CLIENT_ID = os.environ.get("AUTH0_CLIENT_ID")
    AUTH0_CLIENT_SECRET = os.environ.get("AUTH0_CLIENT_SECRET")
    AUTH0_CALLBACK_URL = os.environ.get("AUTH0_CALLBACK_URL", "http://localhost:5000/auth/callback")

    # News ingestion
    NEWS_API_KEY = os.environ.get("NEWS_API_KEY")

    # Contact address sent to SEC EDGAR, which asks automated clients for one
    SEC_CONTACT_EMAIL = os.environ.get("SEC_CONTACT_EMAIL")

    # AI summarization
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

    # Email
    SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY")
    MAIL_FROM = os.environ.get("MAIL_FROM", "digest@pulseboard.io")
