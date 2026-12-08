import csv
from io import StringIO

from flask import Blueprint, Response
from sqlalchemy import select

from app.constantes import STATUS_CANCELADO
from app.extensoes import db
from app.formatacao import decimal_dinheiro, texto_data, texto_dinheiro
from app.modelos import Cliente, ItemPedido, Pedido, Produto

bp = Blueprint("relatorios", __name__, url_prefix="/api")

COLUNAS_VENDAS = [
    "pedido_id",
    "data",
    "cliente",
    "tipo_cliente",
    "sku",
    "produto",
    "categoria",
    "quantidade",
    "preco_unitario",
    "total_item",
    "status",
]


@bp.get("/relatorios/vendas.csv")
def vendas_csv():
    consulta = (
        select(
            Pedido.id.label("pedido_id"),
            Pedido.criado_em.label("criado_em"),
            Cliente.nome.label("cliente"),
            Cliente.tipo.label("tipo_cliente"),
            Produto.sku.label("sku"),
            Produto.nome.label("produto"),
            Produto.categoria.label("categoria"),
            ItemPedido.quantidade.label("quantidade"),
            ItemPedido.preco_unitario.label("preco_unitario"),
            Pedido.status.label("status"),
        )
        .join(ItemPedido, ItemPedido.pedido_id == Pedido.id)
        .join(Produto, Produto.id == ItemPedido.produto_id)
        .join(Cliente, Cliente.id == Pedido.cliente_id)
        .where(Pedido.status != STATUS_CANCELADO)
        .order_by(Pedido.id, ItemPedido.id)
    )
    buffer = StringIO(newline="")
    escritor = csv.writer(buffer, lineterminator="\n")
    escritor.writerow(COLUNAS_VENDAS)
    for linha in db.session.execute(consulta):
        total_item = decimal_dinheiro(linha.preco_unitario) * linha.quantidade
        escritor.writerow(
            [
                linha.pedido_id,
                texto_data(linha.criado_em),
                linha.cliente,
                linha.tipo_cliente,
                linha.sku,
                linha.produto,
                linha.categoria,
                linha.quantidade,
                texto_dinheiro(linha.preco_unitario),
                texto_dinheiro(total_item),
                linha.status,
            ]
        )
    return Response(
        buffer.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="vendas.csv"'},
    )
