from flask import jsonify


def json_erro(mensagem: str, status: int):
    return jsonify({"erro": mensagem}), status
