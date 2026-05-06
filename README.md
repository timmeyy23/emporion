# Emporion

[![CI](https://github.com/your-org/emporion/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/emporion/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)

**Emporion** (griech. *ἐμπόριον* — Handelsplatz, Markt) ist eine KI-gestützte Marketplace-Intelligence-Plattform. Sie ermöglicht es, Produktdaten strukturiert zu erfassen, Preisentwicklungen zu verfolgen und über einen MCP-Server direkt von KI-Assistenten wie Claude abfragen zu lassen.

<!-- Demo-GIF: record with `vhs demo.tape` or `terminalizer record demo` and drop the file here -->
> **Demo:** Replace this line with `![Emporion Buyer Agent Demo](docs/demo.gif)` once you have recorded a terminal session.

---

## 5-Minuten Quickstart

> Voraussetzungen: Docker, Python 3.11+, [Poetry](https://python-poetry.org/docs/#installation)

```bash
# 1. Repository klonen
git clone https://github.com/your-org/emporion && cd emporion

# 2. Dependencies installieren
poetry install

# 3. Umgebung konfigurieren
cp .env.example .env          # ANTHROPIC_API_KEY eintragen

# 4. Datenbank + API starten
docker compose up db api -d

# 5. Migrationen ausführen
poetry run alembic upgrade head

# 6. Buyer Agent starten
poetry run python agents/buyer_agent.py
```

Das war's. Der Agent sucht Laptops unter 800 EUR, wählt das günstigste Ergebnis und legt automatisch eine Bestellung an.

**API erkunden:** http://localhost:8000/docs

---

## Was ist Emporion?

Emporion verbindet drei Welten:

1. **Strukturierte Produktdaten** — Produkte, Kategorien und Preisverlauf werden in PostgreSQL persistiert und über eine typsichere SQLAlchemy-Schicht verwaltet.
2. **REST-API** — Ein FastAPI-Backend stellt die Daten als saubere HTTP-API bereit, vollständig dokumentiert via OpenAPI.
3. **MCP-Server** — Ein [Model Context Protocol](https://modelcontextprotocol.io/) Server exponiert Marketplace-Tools direkt an KI-Assistenten. Claude (und andere MCP-kompatible Clients) können damit Produkte suchen, Preise analysieren und Markttrends erkennen — ohne eigenen API-Schlüssel oder Middleware.

### Anwendungsfälle

- Preismonitoring über mehrere Quellen hinweg
- KI-gestützte Sortimentsanalyse ("Welche Produkte haben den größten Preisverfall?")
- Automatisierte Kategorie- und Preisintelligenz für E-Commerce-Teams
- Basis für Agenten, die eigenständig Marktdaten abrufen und auswerten

### Buyer Agent

`agents/buyer_agent.py` demonstriert einen vollautonomen Einkaufsagenten:

```
Buyer Agent (Claude claude-sonnet-4-6)
        │
        │  stdio
        ▼
Emporion MCP Server
        │
        │  asyncpg
        ▼
   PostgreSQL
```

```
[1] search_products("laptop", {max_price: 800, currency: "EUR"})
        → [{id, name, price}, ...]
[2] Agent wählt günstigstes Ergebnis
[3] create_order(product_id, quantity=1, buyer_agent_id="buyer-agent-001")
        → {order_id, status: "pending", total_price}
[4] get_order_status(order_id)
        → {status: "pending", ...}
[5] Agent gibt JSON-Summary aus
```

---

## Technologie-Stack

| Schicht | Technologie |
|---|---|
| Backend-Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Datenbank | PostgreSQL 16 |
| ORM | SQLAlchemy 2 (async) |
| Migrationen | Alembic |
| KI-Integration | [MCP SDK](https://github.com/modelcontextprotocol/python-sdk) + Anthropic |
| Dependency Management | [Poetry](https://python-poetry.org/) |
| Container | Docker + Docker Compose |

---

## Schnellstart

### Voraussetzungen

- Python 3.11+
- [Poetry](https://python-poetry.org/docs/#installation)
- Docker & Docker Compose

### Mit Docker (empfohlen)

```bash
git clone https://github.com/your-org/emporion
cd emporion
cp .env.example .env          # Secrets anpassen
docker compose up --build
```

Die API ist dann erreichbar unter:
- API: http://localhost:8000
- OpenAPI Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Lokal (ohne Docker)

```bash
poetry install
cp .env.example .env

# PostgreSQL starten (z.B. nur die DB via Docker)
docker compose up db -d

# Migrationen ausführen
poetry run alembic upgrade head

# API starten
poetry run uvicorn emporion.main:app --reload

# MCP-Server starten (in einem separaten Terminal)
poetry run emporion-mcp
```

---

## MCP-Server konfigurieren

Der MCP-Server kommuniziert direkt mit PostgreSQL — kein HTTP-Umweg über die REST-API. Er exponiert vier Tools:

| Tool | Beschreibung |
|---|---|
| `search_products(query, filters?)` | Volltextsuche über Name, Beschreibung und SKU. Filter: `category`, `min_price`, `max_price`, `currency`, `limit`, `offset` |
| `get_product(id)` | Vollständige Produktdetails per UUID |
| `create_order(product_id, quantity, buyer_agent_id)` | Legt eine neue Bestellung an, Preis wird zum Zeitpunkt der Bestellung gesperrt |
| `get_order_status(order_id)` | Aktueller Status und Details einer Bestellung |

### Claude Code / Claude Desktop

Die `mcp.json` im Projektroot direkt einbinden:

```bash
claude mcp add --scope project emporion -- poetry run emporion-mcp
```

Oder manuell in `.claude/mcp.json`:

```json
{
  "mcpServers": {
    "emporion": {
      "command": "poetry",
      "args": ["run", "emporion-mcp"],
      "cwd": "/pfad/zu/emporion",
      "env": {
        "DATABASE_URL": "postgresql+asyncpg://emporion:emporion@localhost:5432/emporion"
      }
    }
  }
}
```

Danach kann Claude direkt Marketplace-Abfragen stellen:

> *"Suche alle Produkte unter 50 EUR in der Kategorie Elektronik"*
> *"Bestelle 3 Einheiten von Produkt `<uuid>` für Agent `buyer-001`"*
> *"Was ist der aktuelle Status von Bestellung `<uuid>`?"*

---

## Projektstruktur

```
emporion/
├── emporion/
│   ├── api/
│   │   └── routers/        # FastAPI Route Handler
│   │       ├── health.py
│   │       └── products.py
│   ├── core/
│   │   ├── config.py       # Pydantic Settings
│   │   └── security.py     # JWT / Password Hashing
│   ├── db/
│   │   └── base.py         # Async Engine & Session
│   ├── models/             # SQLAlchemy ORM Models
│   │   ├── product.py
│   │   ├── order.py
│   │   └── user.py
│   ├── mcp/
│   │   ├── server.py       # MCP Server (4 Tools, direkt gegen PG)
│   │   └── repositories.py # SQL-Queries isoliert
│   └── main.py             # FastAPI App Entry Point
├── agents/
│   └── buyer_agent.py      # Autonomer Einkaufsagent (Claude + MCP)
├── tests/
├── docker/
│   └── Dockerfile
├── docker-compose.yml
├── mcp.json                # MCP-Konfiguration für Claude Code
├── alembic.ini
└── pyproject.toml
```

### Buyer Agent starten

```bash
# Sicherstellen dass PostgreSQL läuft (z.B. via Docker):
docker compose up db -d

# Migrationen ausführen:
poetry run alembic upgrade head

# Agent starten:
export ANTHROPIC_API_KEY=sk-ant-...
poetry run python agents/buyer_agent.py
```

Beispiel-Output:
```
[buyer-agent] Connecting to Emporion MCP server …
[buyer-agent] Tools available: ['search_products', 'get_product', 'create_order', 'get_order_status']
[buyer-agent] Starting agentic loop (model=claude-sonnet-4-6) …

--- Iteration 1 ---
[claude] stop_reason=tool_use
[tool:search_products] → {"results": [...], "count": 3}
--- Iteration 2 ---
[claude] I found 3 laptops under 800 EUR. The cheapest is "ThinkPad E14" at 699.00 EUR …
[tool:create_order] → {"success": true, "order": {"id": "...", "status": "pending"}}
--- Iteration 3 ---
[claude] stop_reason=end_turn

==================================================
MISSION SUMMARY
==================================================
  status      : success
  order_id    : f3a1c2d4-...
  product     : ThinkPad E14
  price       : 699.00
  currency    : EUR
==================================================
```

---

## Entwicklung

```bash
# Linting & Formatting
poetry run ruff check .
poetry run ruff format .

# Type Checking
poetry run mypy emporion

# Tests
poetry run pytest --cov=emporion

# Neue Migration erstellen
poetry run alembic revision --autogenerate -m "beschreibung"
poetry run alembic upgrade head
```

---

## Beitragen

Beiträge sind willkommen! Bitte lies [CONTRIBUTING.md](CONTRIBUTING.md) bevor du einen PR öffnest.

- [Bug melden](.github/ISSUE_TEMPLATE/bug_report.md)
- [Feature vorschlagen](.github/ISSUE_TEMPLATE/feature_request.md)
- [Diskussionen](https://github.com/your-org/emporion/discussions)

## Lizenz

Veröffentlicht unter der [MIT License](LICENSE) — freie Nutzung, auch kommerziell.
