"""Envio de eventos para o n8n.

N8N_WEBHOOK_URL vazia desliga a integração. Falha de rede ou HTTP nunca
propaga: o pedido já foi confirmado no banco.
"""

import requests
from flask import current_app


def notificar_pedido_criado(dados: dict) -> None:
    _publicar("pedido.criado", dados)


def notificar_estoque_baixo(dados: dict) -> None:
    _publicar("estoque.baixo", dados)


def _publicar(evento: str, dados: dict) -> None:
    url = (current_app.config.get("N8N_WEBHOOK_URL") or "").strip()
    if not url:
        return
    try:
        resposta = requests.post(url, json={"evento": evento, "dados": dados}, timeout=3)
        resposta.raise_for_status()
    except Exception:
        current_app.logger.exception("Falha ao enviar webhook %s", evento)
        return
    current_app.logger.info("Webhook %s enviado", evento)
