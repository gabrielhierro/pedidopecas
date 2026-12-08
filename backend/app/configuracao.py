import os


def normalizar_url_banco(url: str) -> str:
    """O Render ainda entrega postgres://, esquema que o SQLAlchemy 2 não aceita."""
    if url.lower().startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def _flag(nome: str, padrao: str = "false") -> bool:
    return os.getenv(nome, padrao).strip().lower() in {"1", "true", "sim", "yes"}


def _porta() -> int:
    bruto = os.getenv("PORT", "5000")
    try:
        return int(bruto)
    except ValueError as exc:
        raise RuntimeError("PORT deve ser um número inteiro") from exc


def _url_banco() -> str:
    bruta = os.getenv("DATABASE_URL", "").strip()
    if not bruta:
        bruta = "postgresql://pedidopecas:pedidopecas@localhost:5432/pedidopecas"
    return normalizar_url_banco(bruta)


def _origens_cors() -> list[str]:
    bruto = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
    return [origem.strip() for origem in bruto.split(",") if origem.strip()]


class Configuracao:
    PORT = _porta()
    SQLALCHEMY_DATABASE_URI = _url_banco()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = _origens_cors()
    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "").strip()
    SEED_ON_START = _flag("SEED_ON_START")
    TESTING = False
