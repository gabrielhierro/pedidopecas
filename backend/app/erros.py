from collections.abc import Callable
from functools import wraps
from typing import Any

from app.extensoes import db
from app.respostas import json_erro


class ErroAPI(Exception):
    def __init__(self, mensagem: str, status: int) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status


def tratar_erros_api(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def envelope(*args: Any, **kwargs: Any) -> Any:
        try:
            return view(*args, **kwargs)
        except ErroAPI as erro:
            db.session.rollback()
            return json_erro(erro.mensagem, erro.status)

    return envelope
