from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app.extensoes import db
from app.respostas import json_erro

bp = Blueprint("saude", __name__, url_prefix="/api")
bp_raiz = Blueprint("raiz", __name__)


@bp_raiz.get("/")
def index():
    return jsonify(
        {
            "servico": "PedidoPeças API",
            "status": "online",
            "versao": "1.0",
            "endpoints": {
                "health": "/api/health",
                "produtos": "/api/produtos",
                "clientes": "/api/clientes",
                "pedidos": "/api/pedidos",
            },
        }
    )


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("Healthcheck falhou")
        return json_erro("Banco indisponível", 503)
    return jsonify({"status": "ok"})