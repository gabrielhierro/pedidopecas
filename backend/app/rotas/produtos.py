from flask import Blueprint, jsonify, request
from sqlalchemy import func, or_, select

from app.erros import ErroAPI, tratar_erros_api
from app.extensoes import db
from app.modelos import Produto

bp = Blueprint("produtos", __name__, url_prefix="/api")


@bp.get("/produtos")
@tratar_erros_api
def listar_produtos():
    pagina, por_pagina = _paginacao()
    q = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()
    filtros = []
    if q:
        termo = f"%{_escapar_like(q)}%"
        filtros.append(
            or_(
                Produto.sku.ilike(termo, escape="\\"),
                Produto.nome.ilike(termo, escape="\\"),
                Produto.aplicacao.ilike(termo, escape="\\"),
            )
        )
    if categoria:
        filtros.append(Produto.categoria.ilike(_escapar_like(categoria), escape="\\"))

    contagem = select(func.count(Produto.id))
    dados = select(Produto)
    if filtros:
        contagem = contagem.where(*filtros)
        dados = dados.where(*filtros)

    total = db.session.scalar(contagem) or 0
    paginas = (total + por_pagina - 1) // por_pagina if total else 0
    produtos = db.session.scalars(
        dados.order_by(Produto.nome, Produto.id).offset((pagina - 1) * por_pagina).limit(por_pagina)
    ).all()
    return jsonify(
        {
            "produtos": [produto.para_dict() for produto in produtos],
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total": total,
            "paginas": paginas,
        }
    )


@bp.get("/produtos/estoque-critico")
def estoque_critico():
    consulta = (
        select(Produto).where(Produto.estoque <= Produto.estoque_minimo).order_by(Produto.sku)
    )
    produtos = db.session.scalars(consulta).all()
    return jsonify({"produtos": [produto.para_dict() for produto in produtos]})


@bp.get("/categorias")
def listar_categorias():
    consulta = select(Produto.categoria).distinct().order_by(Produto.categoria)
    return jsonify({"categorias": list(db.session.scalars(consulta).all())})


def _paginacao() -> tuple[int, int]:
    pagina = _inteiro_query("page", 1)
    por_pagina = _inteiro_query("per_page", 20)
    if por_pagina > 100:
        raise ErroAPI("per_page máximo é 100", 400)
    return pagina, por_pagina


def _inteiro_query(nome: str, padrao: int) -> int:
    bruto = request.args.get(nome, "").strip()
    if bruto == "":
        return padrao
    if not bruto.isdigit() or int(bruto) < 1:
        raise ErroAPI(f"{nome} inválido", 400)
    return int(bruto)


def _escapar_like(valor: str) -> str:
    return valor.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
