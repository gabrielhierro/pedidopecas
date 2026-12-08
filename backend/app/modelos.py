from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, UniqueConstraint

from app.constantes import STATUS_PENDENTE, STATUS_VALIDOS, TIPOS_CLIENTE
from app.extensoes import db
from app.formatacao import texto_data_hora, texto_dinheiro

_STATUS_SQL = ", ".join(f"'{status}'" for status in STATUS_VALIDOS)
_TIPOS_SQL = ", ".join(f"'{tipo}'" for tipo in TIPOS_CLIENTE)


class Produto(db.Model):
    __tablename__ = "produtos"
    __table_args__ = (
        CheckConstraint("estoque >= 0", name="ck_produto_estoque_nao_negativo"),
        CheckConstraint("estoque_minimo >= 0", name="ck_produto_estoque_minimo_nao_negativo"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(20), unique=True, nullable=False)
    nome = db.Column(db.String(200), nullable=False)
    categoria = db.Column(db.String(60), nullable=False, index=True)
    aplicacao = db.Column(db.String(160), nullable=False)
    preco = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)
    estoque = db.Column(db.Integer, nullable=False)
    estoque_minimo = db.Column(db.Integer, nullable=False)

    itens = db.relationship("ItemPedido", back_populates="produto")

    def para_dict(self) -> dict:
        return {
            "id": self.id,
            "sku": self.sku,
            "nome": self.nome,
            "categoria": self.categoria,
            "aplicacao": self.aplicacao,
            "preco": texto_dinheiro(self.preco),
            "estoque": self.estoque,
            "estoque_minimo": self.estoque_minimo,
        }


class Cliente(db.Model):
    __tablename__ = "clientes"
    __table_args__ = (CheckConstraint(f"tipo IN ({_TIPOS_SQL})", name="ck_cliente_tipo"),)

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(160), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)
    cidade = db.Column(db.String(80), nullable=False)

    pedidos = db.relationship("Pedido", back_populates="cliente")

    def para_dict(self) -> dict:
        return {
            "id": self.id,
            "nome": self.nome,
            "tipo": self.tipo,
            "cidade": self.cidade,
        }


class Pedido(db.Model):
    __tablename__ = "pedidos"
    __table_args__ = (CheckConstraint(f"status IN ({_STATUS_SQL})", name="ck_pedido_status"),)

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDENTE, index=True)
    criado_em = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    total = db.Column(db.Numeric(12, 2, asdecimal=True), nullable=False)

    cliente = db.relationship("Cliente", back_populates="pedidos")
    itens = db.relationship(
        "ItemPedido",
        back_populates="pedido",
        cascade="all, delete-orphan",
        order_by="ItemPedido.id",
    )

    def para_dict(self) -> dict:
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "cliente": self.cliente.nome,
            "tipo_cliente": self.cliente.tipo,
            "cidade": self.cliente.cidade,
            "status": self.status,
            "criado_em": texto_data_hora(self.criado_em),
            "total": texto_dinheiro(self.total),
            "itens": [item.para_dict() for item in self.itens],
        }


class ItemPedido(db.Model):
    __tablename__ = "itens_pedido"
    __table_args__ = (
        UniqueConstraint("pedido_id", "produto_id", name="uq_item_pedido_produto"),
        CheckConstraint("quantidade > 0", name="ck_item_quantidade_positiva"),
    )

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False, index=True)
    produto_id = db.Column(db.Integer, db.ForeignKey("produtos.id"), nullable=False, index=True)
    quantidade = db.Column(db.Integer, nullable=False)
    preco_unitario = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)

    pedido = db.relationship("Pedido", back_populates="itens")
    produto = db.relationship("Produto", back_populates="itens")

    def para_dict(self) -> dict:
        return {
            "id": self.id,
            "produto_id": self.produto_id,
            "sku": self.produto.sku,
            "nome": self.produto.nome,
            "quantidade": self.quantidade,
            "preco_unitario": texto_dinheiro(self.preco_unitario),
        }
