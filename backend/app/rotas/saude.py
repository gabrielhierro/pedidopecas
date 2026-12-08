from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app.extensoes import db
from app.respostas import json_erro

bp = Blueprint("saude", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("Healthcheck falhou")
        return json_erro("Banco indisponível", 503)
    return jsonify({"status": "ok"})
