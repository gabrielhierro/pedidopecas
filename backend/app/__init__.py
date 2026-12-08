from flask import Flask
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from app.configuracao import Configuracao
from app.extensoes import db
from app.respostas import json_erro


def create_app(classe_config=None):
    aplicacao = Flask(__name__)
    aplicacao.config.from_object(classe_config or Configuracao)
    if aplicacao.config.get("TESTING"):
        aplicacao.testing = True
    aplicacao.json.ensure_ascii = False

    db.init_app(aplicacao)
    CORS(aplicacao, resources={r"/api/*": {"origins": aplicacao.config["CORS_ORIGINS"]}})

    from app.rotas import registrar_rotas
    from app.seed import registrar_comando_seed

    registrar_rotas(aplicacao)
    registrar_comando_seed(aplicacao)
    _registrar_erros(aplicacao)

    with aplicacao.app_context():
        import app.modelos  # noqa: F401

        db.create_all()
        if aplicacao.config.get("SEED_ON_START"):
            from app.seed import popular

            resultado = popular()
            aplicacao.logger.info(resultado["mensagem"])

    return aplicacao


def _registrar_erros(aplicacao: Flask) -> None:
    @aplicacao.errorhandler(404)
    def nao_encontrado(_erro):
        return json_erro("Recurso não encontrado", 404)

    @aplicacao.errorhandler(405)
    def metodo_nao_permitido(_erro):
        return json_erro("Método não permitido", 405)

    if aplicacao.testing:
        return

    @aplicacao.errorhandler(Exception)
    def erro_interno(exc):
        if isinstance(exc, HTTPException):
            return json_erro("Erro na requisição", exc.code or 500)
        aplicacao.logger.exception("Erro não tratado")
        return json_erro("Erro interno do servidor", 500)
