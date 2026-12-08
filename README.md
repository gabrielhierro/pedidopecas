# PedidoPeças — Portal B2B, Automação de Estoque e BI

Plataforma full-stack para gestão de pedidos B2B de autopeças, controle transacional de inventário com bloqueio de concorrência, automação de alertas em tempo real via webhooks e painel executivo de Business Intelligence.

---

## Links da Aplicação em Produção

- **Portal Web (Frontend — Vercel):** https://pedidopecas.vercel.app/
- **API REST (Backend — Render):** https://pedidopecas.onrender.com
- **Healthcheck da API:** https://pedidopecas.onrender.com/api/health
- **Repositório GitHub:** https://github.com/gabrielhierro/pedidopecas

---

## Arquitetura e Stack Tecnológica

| Camada             | Tecnologias                                                  | Hospedagem / Ferramenta |
| :----------------- | :----------------------------------------------------------- | :---------------------- |
| **Frontend**       | React, Vite, JavaScript / TypeScript, CSS moderno            | Vercel                  |
| **Backend**        | Python 3, Flask, SQLAlchemy, Gunicorn, Pytest, Ruff          | Render                  |
| **Banco de Dados** | PostgreSQL (transações ACID + `SELECT ... FOR UPDATE`)       | Neon                    |
| **Automação**      | Webhooks assíncronos + Workflow n8n + Bot Telegram           | n8n + Cloudflare Tunnel |
| **Analytics & BI** | Power Query (ETL), Modelagem Star Schema, DAX                | Power BI Desktop        |
| **DevOps & CI/CD** | Docker, Docker Compose, GitHub Actions (Lint, Testes, Build) | GitHub                  |

---

## Funcionalidades Principais

1. **Catálogo e Criação de Pedidos B2B:**
   - Consulta de peças por SKU, categoria e disponibilidade em tempo real.
   - Validação de saldo de estoque e baixa atômica com travamento de linha (`FOR UPDATE`) para evitar _race conditions_ em pedidos simultâneos.
   - Estorno automático de estoque em caso de cancelamento de pedidos.

2. **Automação Orientada a Eventos (n8n + Telegram):**
   - Disparo de webhook `pedido.criado` a cada nova ordem registrada no portal.
   - Disparo automático de alerta `estoque.baixo` sempre que a movimentação deixa um SKU igual ou abaixo do estoque mínimo definido.

3. **Dashboard Executivo no Power BI:**
   - Indicadores de faturamento total, ticket médio, volume de pedidos por status e análise de produtos/clientes.

---

## Estrutura do Repositório

```text
pedidopecas/
├── backend/              # API Flask, modelos SQLAlchemy, seed e testes Pytest
├── frontend/             # Aplicação SPA em React + Vite
├── automacao-bi/         # Workflow n8n (.json), datasets CSV e captura do Power BI
├── .github/workflows/    # Pipeline CI (Ruff, Pytest, Vite Build e Docker)
└── docker-compose.yml    # Orquestração local completa (API + Frontend + Postgres)
```

---

## Como Executar Localmente

### Via Docker Compose

```bash
docker compose up --build
```

### Execução Manual (Backend + Frontend)

```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app wsgi seed
flask --app wsgi run

# 2. Frontend (em outro terminal)
cd frontend
npm install
npm run dev
```

---

## Autor

**Gabriel Hierro Amorim dos Santos**  
Graduando em Sistemas de Informação (Unilasalle-RJ) — Maricá, RJ  
[GitHub](https://github.com/gabrielhierro)
