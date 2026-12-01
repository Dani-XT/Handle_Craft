import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR=os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR,".env"))

class Config:
    APP_ENV=os.environ.get("APP_ENV","development").strip().lower()
    IS_PRODUCTION=APP_ENV=="production"

    SECRET_KEY=(
        os.environ.get("SECRET_KEY")
        or "handlekraft-clave-desarrollo-local"
    )

    WTF_CSRF_ENABLED=True
    WTF_CSRF_SECRET_KEY=(
        os.environ.get("WTF_CSRF_SECRET_KEY")
        or SECRET_KEY
    )
    WTF_CSRF_TIME_LIMIT=3600

    SESSION_COOKIE_HTTPONLY=True
    SESSION_COOKIE_SAMESITE="Lax"
    SESSION_COOKIE_SECURE=IS_PRODUCTION

    PUBLIC_BASE_URL=(
        os.environ.get("PUBLIC_BASE_URL")
        or ""
    ).strip().rstrip("/")

    DATABASE_ENGINE=(
        os.environ.get("DATABASE_ENGINE","sqlite")
        .strip()
        .lower()
    )

    if DATABASE_ENGINE=="postgresql":
        DB_HOST=os.environ.get("DB_HOST","localhost").strip()
        DB_PORT=os.environ.get("DB_PORT","5432").strip()
        DB_NAME=os.environ.get("DB_NAME","handlekraft").strip()
        DB_USER=os.environ.get("DB_USER","postgres").strip()
        DB_PASSWORD=os.environ.get("DB_PASSWORD","")

        SQLALCHEMY_DATABASE_URI=(
            "postgresql+psycopg2://"
            f"{quote_plus(DB_USER)}:"
            f"{quote_plus(DB_PASSWORD)}@"
            f"{DB_HOST}:{DB_PORT}/{DB_NAME}"
        )
    else:
        SQLALCHEMY_DATABASE_URI=(
            "sqlite:///"+os.path.join(BASE_DIR,"handlekraft.db")
        )

    SQLALCHEMY_TRACK_MODIFICATIONS=False

    MAIL_SERVER=os.environ.get("MAIL_SERVER") or ""
    MAIL_PORT=int(os.environ.get("MAIL_PORT","587"))
    MAIL_USERNAME=os.environ.get("MAIL_USERNAME") or ""
    MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD") or ""
    MAIL_DEFAULT_SENDER=(
        os.environ.get("MAIL_DEFAULT_SENDER")
        or MAIL_USERNAME
    )
    MAIL_USE_TLS=(
        os.environ.get("MAIL_USE_TLS","true")
        .strip()
        .lower()
        in {"1","true","yes","si","sí","on"}
    )

    OPENAI_API_KEY=os.environ.get("OPENAI_API_KEY") or ""
    OPENAI_MODEL=(
        os.environ.get("OPENAI_MODEL")
        or "gpt-6-luna"
    )

    HANDLEKRAFT_BANCO=(
        os.environ.get("HANDLEKRAFT_BANCO")
        or ""
    )
    HANDLEKRAFT_TIPO_CUENTA=(
        os.environ.get("HANDLEKRAFT_TIPO_CUENTA")
        or ""
    )
    HANDLEKRAFT_NUMERO_CUENTA=(
        os.environ.get("HANDLEKRAFT_NUMERO_CUENTA")
        or ""
    )
    HANDLEKRAFT_TITULAR_CUENTA=(
        os.environ.get("HANDLEKRAFT_TITULAR_CUENTA")
        or ""
    )
    HANDLEKRAFT_RUT_CUENTA=(
        os.environ.get("HANDLEKRAFT_RUT_CUENTA")
        or ""
    )
    HANDLEKRAFT_CORREO_TRANSFERENCIA=(
        os.environ.get("HANDLEKRAFT_CORREO_TRANSFERENCIA")
        or ""
    )

    TRANSBANK_ENVIRONMENT=(
        os.environ.get(
            "TRANSBANK_ENVIRONMENT",
            "integration"
        )
        .strip()
        .lower()
    )

    if TRANSBANK_ENVIRONMENT=="integration":
        TRANSBANK_COMMERCE_CODE=(
            os.environ.get("TRANSBANK_COMMERCE_CODE")
            or "597055555532"
        )
        TRANSBANK_API_KEY=(
            os.environ.get("TRANSBANK_API_KEY")
            or "579B532A7440BB0C9079DED94D31EA1615BACEB56610332264630D42D0A36B1C"
        )
    else:
        TRANSBANK_COMMERCE_CODE=(
            os.environ.get("TRANSBANK_COMMERCE_CODE")
            or ""
        )
        TRANSBANK_API_KEY=(
            os.environ.get("TRANSBANK_API_KEY")
            or ""
        )