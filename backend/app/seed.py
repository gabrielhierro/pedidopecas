"""Carga fictícia para demonstração.

Oficinas, aplicações e peças são inventadas. Não há marcas de fabricantes
de autopeças. `flask seed` pode rodar de novo sem duplicar registros.
"""

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import click
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.constantes import (
    STATUS_CANCELADO,
    STATUS_ENVIADO,
    STATUS_ENTREGUE,
    STATUS_PENDENTE,
    STATUS_SEPARANDO,
)
from app.extensoes import db
from app.formatacao import decimal_dinheiro
from app.modelos import Cliente, ItemPedido, Pedido, Produto

QUANTIDADE_PRODUTOS = 80
QUANTIDADE_CLIENTES = 12
QUANTIDADE_PEDIDOS = 250

SKUS_CRITICOS = frozenset(
    {
        "FLT-0001",
        "FLT-0002",
        "PST-0001",
        "DSC-0001",
        "AMT-0001",
        "VEL-0001",
        "COR-0001",
        "OLE-0001",
        "BAT-0001",
        "LMP-0001",
    }
)

APLICACOES = [
    "Gol G5 1.0 2008-2013",
    "Gol G6 1.6 2013-2016",
    "Uno Mille 1.0 2004-2013",
    "Palio Fire 1.0 2007-2014",
    "Onix 1.0 2013-2019",
    "Prisma 1.4 2013-2019",
    "HB20 1.0 2012-2019",
    "Ka 1.0 2015-2021",
    "Fiesta 1.6 2011-2017",
    "EcoSport 1.6 2013-2019",
    "Corolla 1.8 2009-2014",
    "Etios 1.3 2013-2018",
    "Civic 1.8 2007-2011",
    "Fit 1.4 2009-2014",
    "Strada 1.4 2014-2020",
    "Saveiro 1.6 2010-2016",
    "Compass 2.0 2017-2021",
    "Renegade 1.8 2016-2021",
    "Siena 1.4 2008-2016",
    "Sandero 1.0 2015-2019",
]

GRUPOS = [
    {
        "prefixo": "FLT",
        "categoria": "Filtros",
        "nomes": [
            "Filtro de óleo",
            "Filtro de ar do motor",
            "Filtro de combustível",
            "Filtro de cabine",
        ],
        "quantidade": 12,
        "preco_min": "24.90",
        "preco_max": "79.90",
    },
    {
        "prefixo": "PST",
        "categoria": "Pastilhas",
        "nomes": [
            "Pastilha de freio dianteira",
            "Pastilha de freio traseira",
            "Jogo de pastilhas",
        ],
        "quantidade": 10,
        "preco_min": "79.00",
        "preco_max": "189.00",
    },
    {
        "prefixo": "DSC",
        "categoria": "Discos",
        "nomes": [
            "Disco de freio dianteiro",
            "Disco de freio traseiro",
            "Disco de freio ventilado",
        ],
        "quantidade": 8,
        "preco_min": "110.00",
        "preco_max": "260.00",
    },
    {
        "prefixo": "AMT",
        "categoria": "Amortecedores",
        "nomes": [
            "Amortecedor dianteiro",
            "Amortecedor traseiro",
            "Kit de batente",
        ],
        "quantidade": 10,
        "preco_min": "150.00",
        "preco_max": "340.00",
    },
    {
        "prefixo": "VEL",
        "categoria": "Velas",
        "nomes": ["Vela de ignição", "Jogo de velas", "Vela resistor"],
        "quantidade": 8,
        "preco_min": "18.00",
        "preco_max": "72.00",
    },
    {
        "prefixo": "COR",
        "categoria": "Correias",
        "nomes": ["Correia dentada", "Correia auxiliar", "Kit de correia"],
        "quantidade": 8,
        "preco_min": "45.00",
        "preco_max": "210.00",
    },
    {
        "prefixo": "OLE",
        "categoria": "Óleos",
        "nomes": [
            "Óleo de motor sintético 5W30",
            "Óleo de motor semissintético 10W40",
            "Óleo de motor mineral 15W40",
            "Fluido de freio DOT 4",
        ],
        "quantidade": 10,
        "preco_min": "28.00",
        "preco_max": "96.00",
    },
    {
        "prefixo": "BAT",
        "categoria": "Baterias",
        "nomes": ["Bateria 45Ah", "Bateria 60Ah", "Bateria 70Ah"],
        "quantidade": 6,
        "preco_min": "320.00",
        "preco_max": "540.00",
    },
    {
        "prefixo": "LMP",
        "categoria": "Lâmpadas",
        "nomes": ["Lâmpada de farol", "Lâmpada de lanterna", "Lâmpada de painel"],
        "quantidade": 8,
        "preco_min": "12.00",
        "preco_max": "48.00",
    },
]

CLIENTES_SEED = [
    ("Oficina Largo do Machado", "oficina", "Rio de Janeiro"),
    ("Oficina das Laranjeiras", "oficina", "Rio de Janeiro"),
    ("Oficina Méier Centro", "oficina", "Rio de Janeiro"),
    ("Oficina Barra Sul", "oficina", "Rio de Janeiro"),
    ("Oficina Centro de Niterói", "oficina", "Niterói"),
    ("Oficina Icaraí", "oficina", "Niterói"),
    ("Loja Peças São Cristóvão", "lojista", "Rio de Janeiro"),
    ("Loja Peças Madureira", "lojista", "Rio de Janeiro"),
    ("Loja Peças Fonseca", "lojista", "Niterói"),
    ("Autocenter Botafogo", "autocenter", "Rio de Janeiro"),
    ("Autocenter Campo Grande", "autocenter", "Rio de Janeiro"),
    ("Autocenter Pendotiba", "autocenter", "Niterói"),
]


def registrar_comando_seed(aplicacao) -> None:
    @aplicacao.cli.command("seed")
    def seed() -> None:
        """Popula o banco com dados fictícios, sem duplicar registros."""
        click.echo(popular()["mensagem"])


def popular() -> dict:
    if _banco_tem_produtos():
        return {"criado": False, "mensagem": "Seed ignorado: o banco já possui produtos."}
    try:
        _inserir_dados()
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if _banco_tem_produtos():
            return {
                "criado": False,
                "mensagem": "Seed ignorado: outro processo já populou o banco.",
            }
        raise
    except Exception:
        db.session.rollback()
        raise
    return {
        "criado": True,
        "mensagem": (
            f"Seed concluído: {QUANTIDADE_PRODUTOS} produtos, "
            f"{QUANTIDADE_CLIENTES} clientes e {QUANTIDADE_PEDIDOS} pedidos."
        ),
    }


def _banco_tem_produtos() -> bool:
    total = db.session.scalar(select(func.count()).select_from(Produto))
    return bool(total)


def _inserir_dados() -> None:
    if sum(grupo["quantidade"] for grupo in GRUPOS) != QUANTIDADE_PRODUTOS:
        raise RuntimeError("Catálogo do seed não soma a quantidade de produtos esperada")
    if len(CLIENTES_SEED) != QUANTIDADE_CLIENTES:
        raise RuntimeError("Lista de clientes do seed está inconsistente")

    rng = random.Random(42)
    produtos = _criar_produtos()
    if {produto.sku for produto in produtos if produto.sku in SKUS_CRITICOS} != SKUS_CRITICOS:
        raise RuntimeError("Algum SKU crítico não foi gerado")
    clientes = _criar_clientes()
    db.session.add_all(produtos)
    db.session.add_all(clientes)
    db.session.flush()

    vendaveis = [produto for produto in produtos if produto.sku not in SKUS_CRITICOS]
    agora = datetime.now(UTC)
    for indice in range(QUANTIDADE_PEDIDOS):
        _criar_pedido_seed(rng, clientes, vendaveis, indice, agora)


def _criar_produtos() -> list[Produto]:
    produtos: list[Produto] = []
    contador = 0
    for grupo in GRUPOS:
        nomes = grupo["nomes"]
        for indice in range(grupo["quantidade"]):
            sku = f"{grupo['prefixo']}-{indice + 1:04d}"
            aplicacao = APLICACOES[contador % len(APLICACOES)]
            contador += 1
            fracao = Decimal(indice % 4) / Decimal(3)
            preco = decimal_dinheiro(
                Decimal(grupo["preco_min"])
                + (Decimal(grupo["preco_max"]) - Decimal(grupo["preco_min"])) * fracao
            )
            if sku in SKUS_CRITICOS:
                estoque = 2
                estoque_minimo = 8
            else:
                estoque = 80 + (indice % 30)
                estoque_minimo = 6
            produtos.append(
                Produto(
                    sku=sku,
                    nome=f"{nomes[indice % len(nomes)]} ({aplicacao.rsplit(' ', 1)[0]})",
                    categoria=grupo["categoria"],
                    aplicacao=aplicacao,
                    preco=preco,
                    estoque=estoque,
                    estoque_minimo=estoque_minimo,
                )
            )
    return produtos


def _criar_clientes() -> list[Cliente]:
    return [
        Cliente(nome=nome, tipo=tipo, cidade=cidade) for nome, tipo, cidade in CLIENTES_SEED
    ]


def _criar_pedido_seed(rng, clientes, vendaveis, indice: int, agora: datetime) -> None:
    dias = (indice * 60) // QUANTIDADE_PEDIDOS
    criado_em = agora - timedelta(days=dias, minutes=rng.randint(0, 1439))
    status = _status_do_pedido(indice, dias)
    escolhidos = _escolher_itens(rng, vendaveis, indice)
    pedido = Pedido(
        cliente=clientes[indice % len(clientes)],
        status=status,
        criado_em=criado_em,
        total=decimal_dinheiro(0),
    )
    db.session.add(pedido)
    total = decimal_dinheiro(0)
    for produto, quantidade in escolhidos:
        if status != STATUS_CANCELADO:
            produto.estoque -= quantidade
        preco = decimal_dinheiro(produto.preco)
        total += preco * quantidade
        pedido.itens.append(
            ItemPedido(produto=produto, quantidade=quantidade, preco_unitario=preco)
        )
    pedido.total = decimal_dinheiro(total)


def _status_do_pedido(indice: int, dias: int) -> str:
    if indice % 20 == 0:
        return STATUS_CANCELADO
    if dias <= 2:
        return STATUS_PENDENTE if indice % 2 else STATUS_SEPARANDO
    if dias <= 8:
        return STATUS_ENVIADO if indice % 2 else STATUS_SEPARANDO
    if dias <= 21:
        return STATUS_ENVIADO
    return STATUS_ENTREGUE


def _escolher_itens(rng, vendaveis, indice: int) -> list[tuple[Produto, int]]:
    escolhidos: list[tuple[Produto, int]] = []
    usados: set[int] = set()
    for _ in range(1 + (indice % 3)):
        quantidade = 1 + rng.randint(0, 2)
        produto = _candidato(rng, vendaveis, usados, quantidade)
        if produto is None:
            produto = _candidato(rng, vendaveis, usados, 1)
            quantidade = 1
        if produto is None:
            break
        usados.add(produto.id)
        escolhidos.append((produto, quantidade))
    if not escolhidos:
        raise RuntimeError("Seed sem estoque disponível para montar o pedido")
    return escolhidos


def _candidato(rng, vendaveis, usados: set[int], quantidade: int) -> Produto | None:
    candidatos = [
        produto
        for produto in vendaveis
        if produto.id not in usados and produto.estoque - quantidade > produto.estoque_minimo
    ]
    if not candidatos:
        return None
    return rng.choice(candidatos)
