from decimal import Decimal
from unittest.mock import patch

import pytest

from app import create_app
from app.extensoes import db
from app.modelos import Cliente, Produto


class ConfigTeste:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["*"]
    SEED_ON_START = False
    N8N_WEBHOOK_URL = "http://localhost:5678/webhook/teste"


@pytest.fixture
def client():
    app = create_app(ConfigTeste)
    with app.app_context():
        c = Cliente(nome="Oficina Teste", tipo="oficina", cidade="Niterói")
        p1 = Produto(
            sku="FLT-0001",
            nome="Filtro de Óleo",
            categoria="Filtros",
            aplicacao="Gol G5 1.0",
            preco=Decimal("35.00"),
            estoque=10,
            estoque_minimo=3,
        )
        p2 = Produto(
            sku="PST-0002",
            nome="Pastilha de Freio",
            categoria="Freios",
            aplicacao="Onix 1.4",
            preco=Decimal("120.00"),
            estoque=2,
            estoque_minimo=5,
        )
        db.session.add_all([c, p1, p2])
        db.session.commit()
        app.config["IDS"] = {"cliente": c.id, "p1": p1.id, "p2": p2.id}

    with app.test_client() as test_client:
        yield test_client, app.config["IDS"]


def test_pedido_valido_baixa_estoque(client):
    http, ids = client
    with patch("app.servicos.webhooks.requests.post") as mock_post:
        resp = http.post(
            "/api/pedidos",
            json={
                "cliente_id": ids["cliente"],
                "itens": [{"produto_id": ids["p1"], "quantidade": 3}],
            },
        )
    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["total"] == "105.00"
    assert mock_post.called

    prods = http.get("/api/produtos?q=FLT-0001").get_json()["produtos"]
    assert prods[0]["estoque"] == 7


def test_estoque_insuficiente_retorna_409(client):
    http, ids = client
    resp = http.post(
        "/api/pedidos",
        json={"cliente_id": ids["cliente"], "itens": [{"produto_id": ids["p2"], "quantidade": 5}]},
    )
    assert resp.status_code == 409
    prods = http.get("/api/produtos?q=PST-0002").get_json()["produtos"]
    assert prods[0]["estoque"] == 2


def test_cancelamento_devolve_estoque(client):
    http, ids = client
    with patch("app.servicos.webhooks.requests.post"):
        criado = http.post(
            "/api/pedidos",
            json={
                "cliente_id": ids["cliente"],
                "itens": [{"produto_id": ids["p1"], "quantidade": 4}],
            },
        ).get_json()

    resp = http.patch(f"/api/pedidos/{criado['id']}/status", json={"status": "CANCELADO"})
    assert resp.status_code == 200
    prods = http.get("/api/produtos?q=FLT-0001").get_json()["produtos"]
    assert prods[0]["estoque"] == 10


def test_transicao_status_invalida(client):
    http, ids = client
    with patch("app.servicos.webhooks.requests.post"):
        criado = http.post(
            "/api/pedidos",
            json={
                "cliente_id": ids["cliente"],
                "itens": [{"produto_id": ids["p1"], "quantidade": 1}],
            },
        ).get_json()

    resp = http.patch(f"/api/pedidos/{criado['id']}/status", json={"status": "ENTREGUE"})
    assert resp.status_code in (400, 409)


def test_estoque_critico_lista_corretamente(client):
    http, _ = client
    resp = http.get("/api/produtos/estoque-critico")
    assert resp.status_code == 200
    skus = [p["sku"] for p in resp.get_json()["produtos"]]
    assert "PST-0002" in skus
    assert "FLT-0001" not in skus


def test_falha_webhook_nao_quebra_pedido(client):
    http, ids = client
    with patch("app.servicos.webhooks.requests.post", side_effect=RuntimeError("n8n offline")):
        resp = http.post(
            "/api/pedidos",
            json={
                "cliente_id": ids["cliente"],
                "itens": [{"produto_id": ids["p1"], "quantidade": 1}],
            },
        )
    assert resp.status_code == 201
