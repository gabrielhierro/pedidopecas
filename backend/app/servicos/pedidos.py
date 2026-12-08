from sqlalchemy import select

from app.constantes import STATUS_CANCELADO, STATUS_PENDENTE, STATUS_VALIDOS, TRANSICOES_STATUS
from app.erros import ErroAPI
from app.extensoes import db
from app.formatacao import decimal_dinheiro, texto_dinheiro
from app.modelos import Cliente, ItemPedido, Pedido, Produto


def criar_pedido(cliente_id: object, itens_brutos: object) -> tuple[dict, dict, list[dict]]:
    try:
        cliente_id_int = _inteiro_positivo(cliente_id, "cliente_id")
        quantidades = _quantidades_por_produto(itens_brutos)
        cliente = db.session.get(Cliente, cliente_id_int)
        if cliente is None:
            raise ErroAPI("Cliente não encontrado", 404)

        ids = sorted(quantidades)
        produtos = {produto.id: produto for produto in _travar_produtos(ids)}
        if set(produtos) != set(ids):
            raise ErroAPI("Produto não encontrado", 404)

        insuficientes = [
            produtos[produto_id].sku
            for produto_id in ids
            if produtos[produto_id].estoque < quantidades[produto_id]
        ]
        if insuficientes:
            raise ErroAPI(
                "Estoque insuficiente para: " + ", ".join(insuficientes),
                409,
            )

        alertas: list[dict] = []
        for produto_id in ids:
            produto = produtos[produto_id]
            estava_acima = produto.estoque > produto.estoque_minimo
            produto.estoque -= quantidades[produto_id]
            if estava_acima and produto.estoque <= produto.estoque_minimo:
                alertas.append(
                    {
                        "sku": produto.sku,
                        "nome": produto.nome,
                        "estoque": produto.estoque,
                        "estoque_minimo": produto.estoque_minimo,
                    }
                )

        pedido = Pedido(cliente=cliente, status=STATUS_PENDENTE, total=decimal_dinheiro(0))
        db.session.add(pedido)
        itens_evento: list[dict] = []
        total = decimal_dinheiro(0)
        for produto_id in ids:
            produto = produtos[produto_id]
            quantidade = quantidades[produto_id]
            preco = decimal_dinheiro(produto.preco)
            total += preco * quantidade
            pedido.itens.append(
                ItemPedido(produto=produto, quantidade=quantidade, preco_unitario=preco)
            )
            itens_evento.append(
                {
                    "produto_id": produto.id,
                    "sku": produto.sku,
                    "nome": produto.nome,
                    "quantidade": quantidade,
                    "preco_unitario": texto_dinheiro(preco),
                }
            )
        pedido.total = decimal_dinheiro(total)
        db.session.flush()
        resposta = pedido.para_dict()
        evento = {
            "pedido_id": pedido.id,
            "cliente": cliente.para_dict(),
            "total": texto_dinheiro(pedido.total),
            "itens": itens_evento,
        }
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return resposta, evento, alertas


def atualizar_status(pedido_id: int, novo_status: object) -> dict:
    try:
        if not isinstance(novo_status, str) or novo_status not in STATUS_VALIDOS:
            raise ErroAPI("Status inválido", 400)
        pedido = db.session.get(Pedido, pedido_id)
        if pedido is None:
            raise ErroAPI("Pedido não encontrado", 404)
        if novo_status not in TRANSICOES_STATUS[pedido.status]:
            raise ErroAPI(
                f"Transição de {pedido.status} para {novo_status} não é permitida",
                409,
            )
        if novo_status == STATUS_CANCELADO:
            _devolver_estoque(pedido)
        pedido.status = novo_status
        resposta = pedido.para_dict()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return resposta


def _devolver_estoque(pedido: Pedido) -> None:
    itens = list(pedido.itens)
    produtos = {
        produto.id: produto for produto in _travar_produtos([item.produto_id for item in itens])
    }
    for item in itens:
        produtos[item.produto_id].estoque += item.quantidade


def _travar_produtos(ids: list[int]) -> list[Produto]:
    if not ids:
        return []
    ids_ordenados = sorted(set(ids))
    consulta = select(Produto).where(Produto.id.in_(ids_ordenados)).order_by(Produto.id)
    # SQLite não implementa FOR UPDATE; a trava só existe no PostgreSQL.
    if db.session.get_bind().dialect.name != "sqlite":
        consulta = consulta.with_for_update()
    return list(db.session.scalars(consulta).all())


def _quantidades_por_produto(itens_brutos: object) -> dict[int, int]:
    if not isinstance(itens_brutos, list) or not itens_brutos:
        raise ErroAPI("Informe ao menos um item", 400)
    quantidades: dict[int, int] = {}
    for item in itens_brutos:
        if not isinstance(item, dict):
            raise ErroAPI("Item de pedido inválido", 400)
        produto_id = _inteiro_positivo(item.get("produto_id"), "produto_id")
        quantidade = _inteiro_positivo(item.get("quantidade"), "quantidade")
        quantidades[produto_id] = quantidades.get(produto_id, 0) + quantidade
    return quantidades


def _inteiro_positivo(valor: object, campo: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ErroAPI(f"{campo} inválido", 400)
    return valor
