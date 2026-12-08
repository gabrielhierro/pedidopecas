from flask import Blueprint, jsonify
from sqlalchemy import select

from app.extensoes import db
from app.modelos import Cliente

bp = Blueprint("clientes", __name__, url_prefix="/api")


@bp.get("/clientes")
def listar_clientes():
    consulta = select(Cliente).order_by(Cliente.nome)
    clientes = db.session.scalars(consulta).all()
    return jsonify({"clientes": [cliente.para_dict() for cliente in clientes]})
