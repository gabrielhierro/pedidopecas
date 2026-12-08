# PedidoPeças — Portal B2B de Pedidos e Reposição de Autopeças

![CI](https://github.com/gabrielhierro/pedidopecas/actions/workflows/ci.yml/badge.svg)

Sistema full stack B2B desenvolvido para distribuidoras de autopeças atenderem oficinas, lojistas e autocenters com consulta rápida por SKU/aplicação, baixa transacional de estoque e alertas automatizados de reposição.

- **Demo online (Vercel):** [Adicionar link após deploy]
- **API pública (Render):** [Adicionar link após deploy]

## Arquitetura

```mermaid
flowchart LR
    React[Frontend React + Vite] -->|REST JSON| Flask[API Flask + Gunicorn]
    Flask -->|SQLAlchemy| PG[(PostgreSQL)]
    Flask -->|Webhook HTTP| N8N[Automação n8n]
    N8N --> TG[Alerta Telegram]
    Flask -->|GET /relatorios/vendas.csv| PBI[Dashboard Power BI]
