from flask import Flask


def registrar_rotas(aplicacao: Flask) -> None:
    from app.rotas.clientes import bp as bp_clientes
    from app.rotas.pedidos import bp as bp_pedidos
    from app.rotas.produtos import bp as bp_produtos
    from app.rotas.relatorios import bp as bp_relatorios
    from app.rotas.saude import bp as bp_saude

    aplicacao.register_blueprint(bp_saude)
    aplicacao.register_blueprint(bp_produtos)
    aplicacao.register_blueprint(bp_clientes)
    aplicacao.register_blueprint(bp_pedidos)
    aplicacao.register_blueprint(bp_relatorios)
