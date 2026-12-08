from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.erros import ErroAPI, tratar_erros_api
from app.extensoes import db
from app.modelos import ItemPedido, Pedido
from app.servicos.pedidos import atualizar_status, criar_pedido
from app.servicos.webhooks import notificar_estoque_baixo, notificar_pedido_criado

bp = Blueprint("pedidos", __name__, url_prefix="/api")


@bp.get("/pedidos")
@tratar_erros_api
def listar_pedidos():
    consulta = (
        select(Pedido)
        .options(
            selectinload(Pedido.itens).selectinload(ItemPedido.produto),
            selectinload(Pedido.cliente),
        )
        .order_by(Pedido.criado_em.desc(), Pedido.id.desc())
    )
    bruto = request.args.get("cliente_id", "").strip()
    if bruto:
        if not bruto.isdigit() or int(bruto) < 1:
            raise ErroAPI("cliente_id inválido", 400)
        consulta = consulta.where(Pedido.cliente_id == int(bruto))
    pedidos = db.session.scalars(consulta).all()
    return jsonify({"pedidos": [pedido.para_dict() for pedido in pedidos]})


@bp.post("/pedidos")
@tratar_erros_api
def criar():
    corpo = request.get_json(silent=True)
    if not isinstance(corpo, dict):
        raise ErroAPI("JSON inválido", 400)
    resposta, evento, alertas = criar_pedido(corpo.get("cliente_id"), corpo.get("itens"))
    notificar_pedido_criado(evento)
    for alerta in alertas:
        notificar_estoque_baixo(alerta)
    return jsonify(resposta), 201


@bp.patch("/pedidos/<int:pedido_id>/status")
@tratar_erros_api
def atualizar(pedido_id: int):
    corpo = request.get_json(silent=True)
    if not isinstance(corpo, dict) or "status" not in corpo:
        raise ErroAPI("Informe o status", 400)
    return jsonify(atualizar_status(pedido_id, corpo.get("status")))
